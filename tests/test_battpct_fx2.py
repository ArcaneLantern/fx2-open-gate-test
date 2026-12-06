"""Tests for battpct_fx2_v1 (third-party battery % + #0x462 caution bypass) and stock brightmag verification on ILME-FX2 1.01."""
from __future__ import annotations

import hashlib
import io
import json
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest
from elftools.elf.elffile import ELFFile
from unicorn import UC_ARCH_ARM64, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_ARM, Uc
from unicorn import arm64_const as A64

ROOT = Path(__file__).resolve().parents[1]
CT6 = ROOT / "windows" / "tools" / "camera_tests" / "CT6_memory_read_check"
HELPER_FX2 = CT6 / "helper_fx2"
HELPER_PP = CT6 / "helper_pp"
DESIGNS = ROOT / "windows" / "tools" / "modding" / "designs"
APPFW_SHA256 = "b111be7d3cc36bd031e8a67e36d2b870d6833c1c8326a5b26b72e1b38619a17f"

sys.path.insert(0, str(CT6))
sys.path.insert(0, str(CT6.parent / "CT1_usb_first_contact"))
import fx2_run  # noqa: E402


def _appfw_bytes() -> bytes:
    p = os.environ.get("FX2_APPFW")
    if not p or not Path(p).is_file():
        pytest.skip("FX2_APPFW not set")
    raw = Path(p).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == APPFW_SHA256
    return raw


def _design() -> dict:
    return json.loads((DESIGNS / "battpct_fx2_v1.json").read_text(encoding="utf-8"))


# ---------------- 1. Firmware ground-truth, pins, and disjoint levels ----------------

def test_battpct_pins_guards_and_disjoint_levels() -> None:
    d = _design()
    assert d["design"] == "battpct_fx2_v1"
    assert d["build"] == "fx2_101"
    assert d["camera"].startswith("ILME-FX2")
    assert len(d["patches"]) == 13
    assert len(d["guards"]) == 7

    for step in ("BP36", "BP37", "BP38"):
        fname, sha, _ = fx2_run.WRITE_STEPS[step]
        so = HELPER_FX2 / fname
        assert so.is_file()
        assert hashlib.sha256(so.read_bytes()).hexdigest() == sha
        assert fx2_run.PINS[step] == (fname, sha)

    assert fx2_run.READ_ONLY_STEPS == ("BP36",)
    bp_levels = {fx2_run.LEVELS[s] for s in ("BP36", "BP37", "BP38")}
    assert bp_levels == {3936, 3937, 3938}
    other_levels = {v for k, v in fx2_run.LEVELS.items() if k not in ("BP36", "BP37", "BP38")}
    assert bp_levels.isdisjoint(other_levels)

    h_text = (HELPER_PP / "expected_pb_battpct_fx2_v1.h").read_text(encoding="utf-8")
    assert '#define PB_DESIGN "battpct_fx2_v1"' in h_text
    assert f"#define PB_N_S0 {len(d['patches']) + len(d['guards'])}" in h_text

    raw = _appfw_bytes()
    for g in d["guards"]:
        off = int(g["file_off"], 16)
        want = bytes.fromhex(g["bytes"])
        assert raw[off:off + len(want)] == want
    for p in d["patches"]:
        off = int(p["file_off"], 16)
        want = bytes.fromhex(p["old"])
        assert raw[off:off + len(want)] == want


# ---------------- 2. AArch64 Unicorn behavior simulation on real appFw.so ----------------

def _map_appfw_uc(raw: bytes, patch_sites: bool = False) -> tuple[Uc, dict[int, tuple]]:
    """Map real appFw.so code + feature tables into AArch64 Unicorn with model_idx=25."""
    uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    # Map code + rodata ranges needed (0x1acc000..0x1ad0000 getters, 0x1e34000..0x1e60000,
    # 0x26ff000..0x2701000 battery translators, 0x3a5c000..0x3a60000 feature tables, 0x41de000..0x41df000 jump tables)
    ranges = [
        (0x1ACC000, 0x4000),
        (0x1E34000, 0x2000),
        (0x1E5F000, 0x2000),
        (0x26FF000, 0x2000),
        (0x3A5C000, 0x4000),
        (0x41DE000, 0x2000),
    ]
    for base, sz in ranges:
        uc.mem_map(base, sz)
        uc.mem_write(base, raw[base:base + sz])

    if patch_sites:
        for p in _design()["patches"]:
            va = int(p["va"], 16)
            uc.mem_write(va, bytes.fromhex(p["new"]))

    # model_idx global at 0x5b926b0 = 25 (ILME-FX2 PRODUCT_MODEL_DOC)
    uc.mem_map(0x5B92000, 0x1000)
    uc.mem_write(0x5B926B0, struct.pack("<i", 25))

    # Stack & data scratch
    uc.mem_map(0x10000000, 0x10000)
    uc.mem_map(0x11000000, 0x10000)
    uc.reg_write(A64.UC_ARM64_REG_SP, 0x10008000)

    # Stub region for external helper calls not needed inside slice
    uc.mem_map(0x20000000, 0x10000)
    stubs: dict[int, tuple] = {}
    return uc, stubs


def test_stock_brightmag_natively_unlocked_on_fx2() -> None:
    """Prove Focus Magnifier during Bright Monitoring is already unlocked at stock on FX2 1.01."""
    raw = _appfw_bytes()
    uc, _ = _map_appfw_uc(raw, patch_sites=False)
    ret_sentinel = 0x2000F000

    # 1. feature_manager::exclusive_focus_mag_during_bright_monitoring (0x1acd7ac) returns 0 for model_idx=25
    uc.reg_write(A64.UC_ARM64_REG_X30, ret_sentinel)
    uc.emu_start(0x1ACD7AC, ret_sentinel, count=50)
    assert uc.reg_read(A64.UC_ARM64_REG_PC) == ret_sentinel
    assert uc.reg_read(A64.UC_ARM64_REG_W0) == 0

    # 2. Caller 0x1e34efc checks 0x1acd7ac -> falls straight into bl 0x1e342bc (Focus Magnifier)
    called = []

    def on_code(u, addr, size, _):
        if addr == 0x1E342BC:
            called.append("focus_mag")
            u.emu_stop()
        elif addr == 0x1BC4C4C:
            called.append("blocked")
            u.emu_stop()

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.reg_write(A64.UC_ARM64_REG_X20, 0x11001000)
    uc.emu_start(0x1E34EFC, 0x1E34F20, count=50)
    assert called == ["focus_mag"]


@pytest.mark.parametrize("mode", [1, 0])
def test_battpct_translator_battery_using(mode: int) -> None:
    raw = _appfw_bytes()
    for patched in (False, True):
        uc, _ = _map_appfw_uc(raw, patch_sites=patched)
        out_struct = 0x11000000
        in_struct = 0x11001000
        uc.mem_write(in_struct, b"\x00" * 0x200)
        uc.mem_write(out_struct, b"\x00" * 0x100)
        struct.pack_into("<i", buf := bytearray(0x200), 0x20, mode)
        struct.pack_into("<i", buf, 0x88, 0)
        if mode == 1:
            struct.pack_into("<i", buf, 0x158, 73)  # battery %
            buf[0x1A0] = 1                          # NG flag
        else:
            struct.pack_into("<i", buf, 0x00, 73)   # battery %
            buf[0x48] = 1                           # NG flag
        uc.mem_write(in_struct, bytes(buf))

        ret_sentinel = 0x2000F000
        uc.reg_write(A64.UC_ARM64_REG_X1, out_struct)
        uc.reg_write(A64.UC_ARM64_REG_X3, in_struct)
        uc.reg_write(A64.UC_ARM64_REG_X30, ret_sentinel)
        uc.emu_start(0x26FF7DC, ret_sentinel, count=500)
        assert uc.reg_read(A64.UC_ARM64_REG_PC) == ret_sentinel

        out = bytes(uc.mem_read(out_struct, 0x60))
        pct_val = struct.unpack_from("<i", out, 0x48)[0]
        show_pct = out[0x4E]
        if patched:
            assert pct_val == 73
            assert show_pct == 1
        else:
            assert pct_val == -1
            assert show_pct == 0


@pytest.mark.parametrize("sub_mode", [1, 0])
def test_battpct_translator_battery_sub(sub_mode: int) -> None:
    raw = _appfw_bytes()
    for patched in (False, True):
        uc, _ = _map_appfw_uc(raw, patch_sites=patched)
        out_struct = 0x11000000
        in_struct = 0x11001000
        buf = bytearray(0x200)
        struct.pack_into("<i", buf, 0x178, sub_mode)
        struct.pack_into("<i", buf, 0x20, 0 if sub_mode == 1 else 1)  # present != 3
        struct.pack_into("<i", buf, 0x88, 0)
        if sub_mode == 1:
            struct.pack_into("<i", buf, 0x158, 62)
            buf[0x1A0] = 1
        else:
            struct.pack_into("<i", buf, 0x00, 62)
            buf[0x48] = 1
        uc.mem_write(in_struct, bytes(buf))
        uc.mem_write(out_struct, b"\x00" * 0x100)

        ret_sentinel = 0x2000F000
        uc.reg_write(A64.UC_ARM64_REG_X1, out_struct)
        uc.reg_write(A64.UC_ARM64_REG_X3, in_struct)
        uc.reg_write(A64.UC_ARM64_REG_X30, ret_sentinel)
        uc.emu_start(0x26FFBA0, ret_sentinel, count=500)
        assert uc.reg_read(A64.UC_ARM64_REG_PC) == ret_sentinel

        out = bytes(uc.mem_read(out_struct, 0x60))
        pct_val = struct.unpack_from("<i", out, 0x48)[0]
        show_pct = out[0x4E]
        if patched:
            assert pct_val == 62
            assert show_pct == 1
        else:
            assert pct_val == -1
            assert show_pct == 0


@pytest.mark.parametrize("tot_mode", [0, 1])
def test_battpct_translator_battery_total_amount(tot_mode: int) -> None:
    raw = _appfw_bytes()
    for patched in (False, True):
        uc, _ = _map_appfw_uc(raw, patch_sites=patched)
        out_struct = 0x11000000
        in_struct = 0x11001000
        buf = bytearray(0x200)
        struct.pack_into("<i", buf, 0x130, 0)
        struct.pack_into("<i", buf, 0x20, tot_mode)
        struct.pack_into("<i", buf, 0x88, 1)
        struct.pack_into("<i", buf, 0x00, 55)
        struct.pack_into("<i", buf, 0xF0, 0)
        struct.pack_into("<i", buf, 0xD0, 0)
        buf[0x48] = 1
        buf[0xB0] = 1
        uc.mem_write(in_struct, bytes(buf))
        uc.mem_write(out_struct, b"\x00" * 0x100)

        ret_sentinel = 0x2000F000
        uc.reg_write(A64.UC_ARM64_REG_X1, out_struct)
        uc.reg_write(A64.UC_ARM64_REG_X3, in_struct)
        uc.reg_write(A64.UC_ARM64_REG_X30, ret_sentinel)
        uc.emu_start(0x26FFF48, ret_sentinel, count=500)
        assert uc.reg_read(A64.UC_ARM64_REG_PC) == ret_sentinel

        out = bytes(uc.mem_read(out_struct, 0x60))
        pct_val = struct.unpack_from("<i", out, 0x48)[0]
        show_pct = out[0x4E]
        if patched:
            assert pct_val == 55
            assert show_pct == 1
        else:
            if tot_mode == 0:
                assert show_pct == 0
            assert pct_val == -1


def test_battpct_caution_462_bypass() -> None:
    raw = _appfw_bytes()
    for patched in (False, True):
        uc, _ = _map_appfw_uc(raw, patch_sites=patched)
        # Map stub pages for external calls so UC_HOOK_CODE fires before fetch
        for page in (0x31A6000, 0x2C18000, 0x1E2B000):
            uc.mem_map(page, 0x1000)
            uc.mem_write(page, struct.pack("<I", 0xD65F03C0) * 1024)
        ng_flag_ptr = 0x11002000
        caution_flag_ptr = 0x11002010
        uc.mem_write(ng_flag_ptr, struct.pack("<I", 1))         # battery auth NG == 1
        uc.mem_write(caution_flag_ptr, struct.pack("<B", 0))    # caution not yet accepted

        events = []

        def on_code(u, addr, size, _):
            if addr == 0x2C186FC:
                u.reg_write(A64.UC_ARM64_REG_X0, ng_flag_ptr)
            elif addr == 0x2C1879C:
                u.reg_write(A64.UC_ARM64_REG_X0, caution_flag_ptr)
            elif addr == 0x1E2B284:
                caution_id = struct.unpack("<I", u.mem_read(u.reg_read(A64.UC_ARM64_REG_X1), 4))[0]
                events.append(("caution", caution_id))
                u.emu_stop()
            elif addr == 0x1E5F8FC:
                events.append(("bypassed",))
                u.emu_stop()

        uc.hook_add(UC_HOOK_CODE, on_code)
        sp = uc.reg_read(A64.UC_ARM64_REG_SP)
        uc.reg_write(A64.UC_ARM64_REG_X29, sp)
        uc.reg_write(A64.UC_ARM64_REG_X19, 0x11003000)
        uc.reg_write(A64.UC_ARM64_REG_X20, 0x11003100)
        uc.reg_write(A64.UC_ARM64_REG_X22, sp + 0x5C)
        uc.reg_write(A64.UC_ARM64_REG_X25, 0x11003300)
        uc.emu_start(0x1E5F868, 0x1E5F910, count=200)

        if patched:
            assert events == [("bypassed",)]
        else:
            assert events == [("caution", 0x462)]


# ---------------- 3. AArch64 Unicorn ELF tests for BP36, BP37, BP38 ----------------

def _run_pb_so(
    so_bytes: bytes,
    appfw_buf: bytearray,
    fail_pwrite_at: int | None = None,
) -> tuple[str, str | None, int]:
    """Run BP36/BP37/BP38 constructor in AArch64 Unicorn with virtual /proc/self/maps and /proc/self/mem."""
    uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    load_base = 0x40000000
    app_base = 0x7000000000
    app_len = len(appfw_buf)
    app_map_len = (app_len + 0xFFF) & ~0xFFF
    stack_top = 0x50010000
    ret_sentinel = 0x41FF0000

    uc.mem_map(load_base, 0x100000)
    uc.mem_map(0x41FF0000, 0x1000)
    uc.mem_map(0x50000000, 0x20000)

    elf = ELFFile(io.BytesIO(so_bytes))
    for seg in elf.iter_segments():
        if seg["p_type"] == "PT_LOAD":
            uc.mem_write(load_base + seg["p_vaddr"], seg.data())

    rdyn = elf.get_section_by_name(".rela.dyn")
    if rdyn:
        for r in rdyn.iter_relocations():
            if r["r_info_type"] == 1027:  # R_AARCH64_RELATIVE
                uc.mem_write(load_base + r["r_offset"], struct.pack("<Q", load_base + r["r_addend"]))

    init_sec = elf.get_section_by_name(".init_array")
    ctor = struct.unpack("<Q", uc.mem_read(load_base + init_sec["sh_addr"], 8))[0]

    maps_text = f"{app_base:x}-{app_base + app_map_len:x} r-xp 00000000 00:00 1 /usr/lib/appFw.so\n".encode()
    vfs = {
        "/proc/self/maps": maps_text,
        "/proc/self/mem": b"",
    }
    fds: dict[int, dict] = {}
    next_fd = [10]
    writes: dict[str, bytearray] = {}
    pwrite_count = [0]
    bad: list[str] = []

    def read_cstr(ptr: int) -> str:
        out = bytearray()
        while len(out) < 256:
            b = uc.mem_read(ptr + len(out), 1)[0]
            if b == 0:
                break
            out.append(b)
        return out.decode("utf-8", "replace")

    def on_intr(u, intno, _):
        nr = u.reg_read(A64.UC_ARM64_REG_X8)
        x = lambda i: u.reg_read(getattr(A64, f"UC_ARM64_REG_X{i}"))
        ret = 0
        if nr == 56:  # openat
            path = read_cstr(x(1))
            flags = x(2)
            if path == "/proc/self/mem":
                fd = next_fd[0]
                next_fd[0] += 1
                fds[fd] = {"path": path, "pos": 0}
                ret = fd
            elif flags & 0x43:
                fd = next_fd[0]
                next_fd[0] += 1
                writes[path] = bytearray()
                fds[fd] = {"path": path, "writable": True, "pos": 0}
                ret = fd
            elif path in vfs:
                fd = next_fd[0]
                next_fd[0] += 1
                fds[fd] = {"path": path, "data": vfs[path], "pos": 0}
                ret = fd
            else:
                ret = -2 & 0xFFFFFFFFFFFFFFFF
        elif nr == 57:  # close
            fds.pop(x(0) & 0xFFFFFFFF, None)
        elif nr == 63:  # read
            ent = fds.get(x(0) & 0xFFFFFFFF)
            if not ent or "data" not in ent:
                ret = -9 & 0xFFFFFFFFFFFFFFFF
            else:
                chunk = ent["data"][ent["pos"]:ent["pos"] + x(2)]
                u.mem_write(x(1), chunk)
                ent["pos"] += len(chunk)
                ret = len(chunk)
        elif nr == 64:  # write
            ent = fds.get(x(0) & 0xFFFFFFFF)
            if ent and ent.get("writable"):
                data = bytes(u.mem_read(x(1), x(2)))
                writes[ent["path"]].extend(data)
                ret = len(data)
            else:
                ret = -9 & 0xFFFFFFFFFFFFFFFF
        elif nr == 67:  # pread64
            ent = fds.get(x(0) & 0xFFFFFFFF)
            cnt, off = x(2), x(3)
            if ent and ent["path"] == "/proc/self/mem" and app_base <= off and off + cnt <= app_base + app_len:
                rel = off - app_base
                u.mem_write(x(1), bytes(appfw_buf[rel:rel + cnt]))
                ret = cnt
            else:
                ret = -14 & 0xFFFFFFFFFFFFFFFF
        elif nr == 68:  # pwrite64
            ent = fds.get(x(0) & 0xFFFFFFFF)
            cnt, off = x(2), x(3)
            pwrite_count[0] += 1
            if fail_pwrite_at is not None and pwrite_count[0] == fail_pwrite_at:
                ret = -5 & 0xFFFFFFFFFFFFFFFF
            elif ent and ent["path"] == "/proc/self/mem" and app_base <= off and off + cnt <= app_base + app_len:
                rel = off - app_base
                appfw_buf[rel:rel + cnt] = bytes(u.mem_read(x(1), cnt))
                ret = cnt
            else:
                ret = -14 & 0xFFFFFFFFFFFFFFFF
        elif nr == 175:  # geteuid
            ret = 0
        else:
            bad.append(f"unexpected syscall {nr}")
            u.emu_stop()
        u.reg_write(A64.UC_ARM64_REG_X0, ret)

    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.reg_write(A64.UC_ARM64_REG_SP, stack_top)
    uc.reg_write(A64.UC_ARM64_REG_X30, ret_sentinel)
    uc.emu_start(ctor, ret_sentinel, count=5_000_000)
    txt = bytes(writes.get("/tmp_wbshd/readcheck_result.txt", b"")).decode("utf-8", "replace")
    return txt, bad[0] if bad else None, pwrite_count[0]


def test_bp36_bp37_bp38_lifecycle_and_safety() -> None:
    raw = _appfw_bytes()
    d = _design()
    bp36 = (HELPER_FX2 / fx2_run.PINS["BP36"][0]).read_bytes()
    bp37 = (HELPER_FX2 / fx2_run.PINS["BP37"][0]).read_bytes()
    bp38 = (HELPER_FX2 / fx2_run.PINS["BP38"][0]).read_bytes()

    # Keep only PT_LOAD[0] slice up to 0x2800000 for fast sparse copy (covers all guards and sites)
    slice_len = 0x2800000
    stock_slice = raw[:slice_len]
    buf = bytearray(stock_slice)

    # 1. BP36 on stock -> READY, zero writes
    t, bad, pw = _run_pb_so(bp36, buf)
    assert bad is None and pw == 0
    assert "== level 36 verdict: READY:" in t
    assert bytes(buf) == stock_slice

    # 2. BP37 apply -> DONE, only the 13 sites differ
    t, bad, pw = _run_pb_so(bp37, buf)
    assert bad is None and pw == 13
    assert "DONE: " in t
    site_ranges = [(int(p["file_off"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])) for p in d["patches"]]
    for off, _, nw in site_ranges:
        assert buf[off:off + 4] == nw
    changed_mask = bytearray(stock_slice)
    for off, _, nw in site_ranges:
        changed_mask[off:off + 4] = nw
    assert bytes(buf) == bytes(changed_mask)

    # 3. BP36 on applied -> APPLIED
    t, bad, pw = _run_pb_so(bp36, buf)
    assert bad is None and pw == 0
    assert "== level 36 verdict: APPLIED:" in t

    # 4. BP37 idempotent re-apply -> NOTHING TO DO
    t, bad, pw = _run_pb_so(bp37, buf)
    assert bad is None and pw == 0
    assert "NOTHING TO DO" in t

    # 5. BP38 putback -> DONE, exact byte-for-byte stock restored
    t, bad, pw = _run_pb_so(bp38, buf)
    assert bad is None and pw == 13
    assert "DONE: " in t
    assert bytes(buf) == stock_slice

    # 6. BP36 & BP38 on stock -> READY / NOTHING TO DO
    t, bad, pw = _run_pb_so(bp36, buf)
    assert bad is None and pw == 0
    assert "== level 36 verdict: READY:" in t
    t, bad, pw = _run_pb_so(bp38, buf)
    assert bad is None and pw == 0
    assert "NOTHING TO DO" in t

    # 7. Corrupt each guard -> BP37 refuses and writes nothing; BP36 reports NOT READY
    for g in d["guards"]:
        gbuf = bytearray(stock_slice)
        goff = int(g["file_off"], 16)
        gbuf[goff] ^= 0xFF
        t37, bad37, pw37 = _run_pb_so(bp37, gbuf)
        assert bad37 is None and pw37 == 0
        assert "nothing is written" in t37
        t36, bad36, _ = _run_pb_so(bp36, gbuf)
        assert bad36 is None
        assert "NOT READY" in t36

    # 8. Foreign byte at a site -> BP37 refuses, writes nothing
    fbuf = bytearray(stock_slice)
    foff = int(d["patches"][0]["file_off"], 16)
    fbuf[foff:foff + 4] = b"\xde\xad\xbe\xef"
    t37, bad37, pw37 = _run_pb_so(bp37, fbuf)
    assert bad37 is None and pw37 == 0
    assert "nothing is written" in t37
    assert fbuf[foff:foff + 4] == b"\xde\xad\xbe\xef"

    # 9. Faulty pwrite64 mid-apply (on write #5) -> rolls back sites 1..4 cleanly
    rbuf = bytearray(stock_slice)
    tr, badr, _ = _run_pb_so(bp37, rbuf, fail_pwrite_at=5)
    assert badr is None
    assert "NOT DONE:" in tr
    assert bytes(rbuf) == stock_slice


# ---------------- 4. CLI, desktop options, and launcher wiring ----------------

@pytest.mark.parametrize(
    "argv",
    [
        ["battpct", "--selftest"],
        ["battpct-putback", "--selftest"],
        ["battpct-check", "--selftest"],
        ["--battpct-only", "--dry-run"],
        ["og2560", "--batt-pct", "--dry-run"],
        ["putback-2560", "--batt-pct", "--dry-run"],
    ],
)
def test_battpct_cli_offline(argv: list[str]) -> None:
    r = subprocess.run(
        [sys.executable, "-I", "-B", str(CT6 / "fx2_apply.py"), *argv],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert r.returncode == 0, r.stderr + "\n" + r.stdout
    assert "nothing was sent to any device" in r.stdout.lower()


def test_battpct_desktop_and_launchers_wired() -> None:
    raw = (ROOT / "desktop" / "kit_options.json").read_bytes()
    assert b"\r" not in raw
    opts = json.loads(raw.decode("utf-8"))
    action_args = [tuple(a["args"]) for a in opts["actions"]]
    assert ("battpct",) in action_args
    assert ("battpct-putback",) in action_args
    assert ("battpct-check",) in action_args
    assert "--batt-pct" in opts["extra"]
    assert any(b["args"] == ["--batt-pct"] for b in opts["boxes"])

    for stem in ("battpct_apply", "battpct_putback", "battpct_check"):
        mac = ROOT / "macos" / f"{stem}.command"
        win = ROOT / "windows" / f"{stem}.cmd"
        lin = ROOT / "linux" / f"{stem}.sh"
        assert mac.is_file() and os.access(mac, os.X_OK)
        assert lin.is_file() and os.access(lin, os.X_OK)
        assert win.is_file()
        assert 'run.sh" apply battpct' in mac.read_text()
        assert 'fx2_apply.py" battpct' in lin.read_text()
        assert 'fx2_apply.py" battpct' in win.read_text()
