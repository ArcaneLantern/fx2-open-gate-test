"""Tests for Video Noise Reduction Off suite (nrvoff/nrsoff/lim28off/nrslim28off) on ILME-FX2 1.01."""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

import pytest
from elftools.elf.elffile import ELFFile
from unicorn import (
    UC_ARCH_ARM,
    UC_ARCH_ARM64,
    UC_HOOK_CODE,
    UC_HOOK_INTR,
    UC_MODE_ARM,
    UC_MODE_THUMB,
    Uc,
)
from unicorn import arm64_const as A64
from unicorn import arm_const as ARM

ROOT = Path(__file__).resolve().parents[1]
CT6 = ROOT / "windows" / "tools" / "camera_tests" / "CT6_memory_read_check"
HELPER_FX2 = CT6 / "helper_fx2"
HELPER_H = CT6 / "helper"
DESIGNS = ROOT / "windows" / "tools" / "modding" / "designs"
CPAPP_SHA256 = "eba723db657117a36d9593dacf640840aca893c0d6ee5d728de9d1996b8c5e29"
CP_BASE = 0x108000
CP_END = 0x1351070

sys.path.insert(0, str(CT6))
sys.path.insert(0, str(CT6.parent / "CT1_usb_first_contact"))
import fx2_apply  # noqa: E402
import fx2_run  # noqa: E402


def _cpapp_bytes() -> bytes:
    p = os.environ.get("FX2_CPAPP_B")
    if not p or not Path(p).is_file():
        pytest.skip("FX2_CPAPP_B not set")
    raw = Path(p).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == CPAPP_SHA256
    assert CP_BASE + len(raw) == CP_END
    return raw


def _design_map(name: str) -> dict:
    return json.loads((DESIGNS / f"{name}.json").read_text(encoding="utf-8"))


# ---------------- 1. Firmware guards, headers, designs, pins, levels ----------------

@pytest.mark.parametrize(
    "design_name,apply_step,putback_step",
    [
        ("nrsoff_fx2_v1", "Y16", "Y17"),
        ("nrvoff_fx2_v1", "NV16", "NV17"),
        ("lim28off_fx2_v1", "LM16", "LM17"),
        ("nrslim28off_fx2_v1", "YL16", "YL17"),
    ],
)
def test_design_pins_and_disjoint_levels(design_name: str, apply_step: str, putback_step: str) -> None:
    d = _design_map(design_name)
    assert d["build"] == "fx2_101"
    assert d["camera"].startswith("ILME-FX2")
    assert d["kind"] == "ram_words"
    for step in (apply_step, putback_step):
        fname, sha, _ = fx2_run.WRITE_STEPS[step]
        so = HELPER_FX2 / fname
        assert so.is_file(), f"missing {so}"
        assert hashlib.sha256(so.read_bytes()).hexdigest() == sha
        assert fx2_run.PINS[step] == (fname, sha)

    # New NR levels must not collide with each other or any existing step
    nr_steps = {"Y16", "Y17", "NV16", "NV17", "LM16", "LM17", "YL16", "YL17"}
    nr_levels = {fx2_run.LEVELS[s] for s in nr_steps}
    assert len(nr_levels) == len(nr_steps)
    other_levels = {v for k, v in fx2_run.LEVELS.items() if k not in nr_steps}
    assert nr_levels.isdisjoint(other_levels)

    # Header file pins the exact site words
    h_text = (HELPER_H / f"expected_words_{design_name}.h").read_text(encoding="utf-8")
    assert f'#define WORDS_DESIGN "{design_name}"' in h_text
    for site in d["sites"]:
        addr = int(site["ram_address"], 16)
        assert f"0x{addr:x}" in h_text.lower()


def test_cpapp_guards_match_real_firmware() -> None:
    raw = _cpapp_bytes()
    for name in ("nrsoff_fx2_v1", "nrvoff_fx2_v1", "lim28off_fx2_v1", "nrslim28off_fx2_v1"):
        d = _design_map(name)
        for g in d["guards"]:
            addr = int(g["ram_address"], 16)
            want = bytes.fromhex(g["bytes"])
            if addr < CP_END:
                assert raw[addr - CP_BASE:addr - CP_BASE + len(want)] == want
            else:
                assert want == b"\x00" * len(want)


# ---------------- 2. Thumb-2 Unicorn simulation of real cpapp-b.bin ----------------

def _cp_thumb_uc(raw: bytes) -> Uc:
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    img_sz = ((len(raw) + 0xFFF) & ~0xFFF)
    uc.mem_map(CP_BASE, img_sz)
    uc.mem_write(CP_BASE, raw)
    uc.mem_map(0x18F0000, 0x10000)   # CamNrv .bss page
    uc.mem_map(0x1F40000, 0x10000)   # CAMNRS/LIM28 .bss page
    uc.mem_map(0x3000000, 0x10000)   # scratch structs / stack
    uc.reg_write(ARM.UC_ARM_REG_SP, 0x3008000)
    return uc


def test_thumb2_camnrv_temporal_bypass() -> None:
    raw = _cpapp_bytes()
    for patched, expect_vals in ((False, (1, 0, 1)), (True, (0, 0, 0))):
        uc = _cp_thumb_uc(raw)
        if patched:
            uc.mem_write(0x18F6384, bytes([0x00, 0x01, 0x00, 0x00]))
        fp = 0x3002000
        uc.mem_write(fp + 0x1958, b"\xaa\xbb\xcc")
        uc.reg_write(ARM.UC_ARM_REG_FP, fp)
        uc.reg_write(ARM.UC_ARM_REG_R1, 1)  # != 2 -> stock sets +0x1958=1, +0x195a=1
        uc.emu_start(0x506F78 | 1, 0x506C68, count=200)
        assert uc.reg_read(ARM.UC_ARM_REG_PC) == 0x506C68
        got = tuple(uc.mem_read(fp + 0x1958, 3))
        assert got == expect_vals


def test_thumb2_camnrs_spatial_bypass() -> None:
    raw = _cpapp_bytes()
    sentinel = bytes.fromhex("112233445566778899aabbccddeeff0012345678")
    for patched in (False, True):
        uc = _cp_thumb_uc(raw)
        if patched:
            uc.mem_write(0x1F43380, bytes([0x00, 0x01, 0x00, 0x00]))
        sp = uc.reg_read(ARM.UC_ARM_REG_SP)
        uc.mem_write(sp + 0x18, struct.pack("<I", 0x1F431F0))
        uc.mem_write(sp + 0x0C, struct.pack("<I", 1))
        uc.mem_write(0x3002000, b"\x00" * 0x100)
        uc.mem_write(0x3004000, sentinel)
        uc.reg_write(ARM.UC_ARM_REG_FP, 0x3002000)
        uc.reg_write(ARM.UC_ARM_REG_R6, 0x3004000)
        uc.reg_write(ARM.UC_ARM_REG_R0, 0)

        stop_pcs = []

        def on_code(u, addr, size, _):
            if addr in (0x3B9E60, 0x3B9FF2):
                stop_pcs.append(addr)
                u.emu_stop()

        uc.hook_add(UC_HOOK_CODE, on_code)
        uc.emu_start(0x3B9E32 | 1, 0x3B9FF4, count=200)
        if patched:
            assert stop_pcs == [0x3B9FF2]
            out = bytes(uc.mem_read(0x3004000, len(sentinel)))
            assert out[:12] == b"\x00" * 12
            assert out[12:18] == sentinel[12:18]
            assert out[18:20] == b"\x00\x00"
        else:
            assert stop_pcs == [0x3B9E60]
            assert bytes(uc.mem_read(0x3004000, len(sentinel))) == sentinel


def test_thumb2_lim28_bypass() -> None:
    raw = _cpapp_bytes()
    for word, expect_val in (
        (bytes([0x00, 0x00, 0x00, 0x00]), 1),
        (bytes([0x00, 0x00, 0x00, 0x01]), 0),
        (bytes([0x00, 0x01, 0x00, 0x01]), 0),
    ):
        uc = _cp_thumb_uc(raw)
        uc.mem_write(0x1F43380, word)
        fp = 0x3004100
        uc.mem_write(fp, struct.pack("<I", 0xDEADBEEF))
        uc.reg_write(ARM.UC_ARM_REG_R0, 1)
        uc.reg_write(ARM.UC_ARM_REG_SL, 0x1F431F0)
        uc.reg_write(ARM.UC_ARM_REG_FP, fp)
        uc.emu_start(0x3C4AE4 | 1, 0x3C4AF6, count=100)
        assert uc.reg_read(ARM.UC_ARM_REG_PC) == 0x3C4AF6
        assert struct.unpack("<I", uc.mem_read(fp, 4))[0] == expect_val


# ---------------- 3. AArch64 Unicorn ELF constructor simulation ----------------

class _CpMem:
    """Sparse page-backed coprocessor physical memory (cpapp-b.bin + zeroed BSS)."""

    def __init__(self, image: bytes) -> None:
        self.image = image
        self.pages: dict[int, bytearray] = {}

    def _page(self, addr: int) -> bytearray:
        base = addr & ~0xFFF
        if base not in self.pages:
            p = bytearray(4096)
            if CP_BASE <= base < CP_BASE + len(self.image):
                chunk = self.image[base - CP_BASE:base - CP_BASE + 4096]
                p[:len(chunk)] = chunk
            self.pages[base] = p
        return self.pages[base]

    def read(self, addr: int, n: int) -> bytes:
        return bytes(self._page(addr + k)[(addr + k) & 0xFFF] for k in range(n))

    def write(self, addr: int, data: bytes) -> None:
        for k, v in enumerate(data):
            self._page(addr + k)[(addr + k) & 0xFFF] = v

    def snapshot(self) -> dict[int, bytes]:
        return {a: bytes(p) for a, p in self.pages.items()}


def _run_cp_so(so_bytes: bytes, cp_mem: _CpMem) -> tuple[str, str | None]:
    uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
    load_base = 0x40000000
    import_base = 0x41000000
    stack_top = 0x50010000
    ret_sentinel = 0x41FF0000
    phys_buf = 0x470000000
    va_buf = 0x60000000

    uc.mem_map(load_base, 0x100000)
    uc.mem_map(import_base, 0x10000)
    uc.mem_map(0x41FF0000, 0x1000)
    uc.mem_map(0x50000000, 0x20000)
    uc.mem_map(va_buf, 0x10000)

    import io
    elf = ELFFile(io.BytesIO(so_bytes))
    for seg in elf.iter_segments():
        if seg["p_type"] == "PT_LOAD":
            uc.mem_write(load_base + seg["p_vaddr"], seg.data())

    # Relocate R_AARCH64_RELATIVE (.rela.dyn) and resolve PLT/GOT imports (.rela.plt)
    dynsym = elf.get_section_by_name(".dynsym")
    rdyn = elf.get_section_by_name(".rela.dyn")
    if rdyn:
        for r in rdyn.iter_relocations():
            if r["r_info_type"] == 1027:  # R_AARCH64_RELATIVE
                uc.mem_write(load_base + r["r_offset"], struct.pack("<Q", load_base + r["r_addend"]))

    imports: dict[int, str] = {}
    rplt = elf.get_section_by_name(".rela.plt")
    if rplt:
        for idx, r in enumerate(rplt.iter_relocations()):
            sym = dynsym.get_symbol(r["r_info_sym"]).name if r["r_info_sym"] else ""
            stub = import_base + idx * 16
            uc.mem_write(stub, struct.pack("<I", 0xD65F03C0))  # ret
            uc.mem_write(load_base + r["r_offset"], struct.pack("<Q", stub))
            imports[stub] = sym

    init_sec = elf.get_section_by_name(".init_array")
    ctor = struct.unpack("<Q", uc.mem_read(load_base + init_sec["sh_addr"], 8))[0]

    vfs = {
        "/dev/mem": b"",
        "/proc/self/status": b"Uid:\t0\t0\t0\t0\n",
        "/proc/mounts": b"tmpfs /tmp_wbshd tmpfs rw 0 0\n",
        "/proc/modules": b"",
        "/proc/version": b"Linux version 5.10.0\n",
        "/proc/iomem": b"80000000-8fffffff : System RAM\n",
        "/proc/cmdline": b"console=ttyS0\n",
    }
    fds: dict[int, dict] = {}
    next_fd = [10]
    writes: dict[str, bytearray] = {}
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
            if flags & 0x43:  # O_WRONLY/O_CREAT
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
        elif nr == 175:  # geteuid
            ret = 0
        elif nr == 222:  # mmap
            fd = x(4) & 0xFFFFFFFF
            off = x(5)
            ent = fds.get(fd)
            if ent and ent["path"] == "/dev/mem" and phys_buf <= off < phys_buf + 0x10000:
                ret = va_buf + (off - phys_buf)
            else:
                bad.append(f"unexpected mmap fd={fd} off={off:#x}")
                u.emu_stop()
        elif nr == 215:  # munmap
            ret = 0
        else:
            bad.append(f"unexpected syscall {nr}")
            u.emu_stop()
        u.reg_write(A64.UC_ARM64_REG_X0, ret)

    def on_code(u, addr, size, _):
        if addr not in imports:
            return
        name = imports[addr]
        x = lambda i: u.reg_read(getattr(A64, f"UC_ARM64_REG_X{i}"))
        ret = 0
        if name == "_Z9dmm_allocjPj":
            u.mem_write(x(1), struct.pack("<I", 0x1234))
            ret = phys_buf
        elif name == "_Z8dmm_freej":
            ret = 0
        elif name == "sen_dma_transfer":
            d, src, dst, n = x(0) & 0xFFFFFFFF, x(1), x(2), x(3) & 0xFFFFFFFF
            cp = src if d == 0 else dst
            assert d in (0, 1)
            assert (dst if d == 0 else src) == phys_buf
            assert (cp & 63) == 0 and (n & 63) == 0 and 0 < n <= 4096
            if d == 0:
                u.mem_write(va_buf, cp_mem.read(cp, n))
            else:
                cp_mem.write(cp, bytes(u.mem_read(va_buf, n)))
        else:
            bad.append(f"unexpected import {name}")
            u.emu_stop()
            return
        u.reg_write(A64.UC_ARM64_REG_X0, ret)
        u.reg_write(A64.UC_ARM64_REG_PC, u.reg_read(A64.UC_ARM64_REG_X30))

    uc.hook_add(UC_HOOK_INTR, on_intr)
    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.reg_write(A64.UC_ARM64_REG_SP, stack_top)
    uc.reg_write(A64.UC_ARM64_REG_X30, ret_sentinel)
    uc.emu_start(ctor, ret_sentinel, count=5_000_000)
    txt = bytes(writes.get("/tmp_wbshd/readcheck_result.txt", b"")).decode("utf-8", "replace")
    return txt, bad[0] if bad else None


@pytest.mark.parametrize(
    "design_name,apply_step,putback_step,site_addr,stock_word,target_word",
    [
        ("nrsoff_fx2_v1", "Y16", "Y17", 0x1F43380, bytes.fromhex("00000000"), bytes.fromhex("00010000")),
        ("nrvoff_fx2_v1", "NV16", "NV17", 0x18F6384, bytes.fromhex("00000000"), bytes.fromhex("00010000")),
        ("lim28off_fx2_v1", "LM16", "LM17", 0x1F43380, bytes.fromhex("00000000"), bytes.fromhex("00000001")),
        ("nrslim28off_fx2_v1", "YL16", "YL17", 0x1F43380, bytes.fromhex("00000000"), bytes.fromhex("00010001")),
    ],
)
def test_elf_constructors_apply_idempotent_putback_and_guards(
    design_name: str,
    apply_step: str,
    putback_step: str,
    site_addr: int,
    stock_word: bytes,
    target_word: bytes,
) -> None:
    raw = _cpapp_bytes()
    apply_so = (HELPER_FX2 / fx2_run.PINS[apply_step][0]).read_bytes()
    putback_so = (HELPER_FX2 / fx2_run.PINS[putback_step][0]).read_bytes()
    d = _design_map(design_name)

    def assert_only_site_diff(mem: _CpMem, expected_word: bytes) -> None:
        assert mem.read(site_addr, 4) == expected_word
        for a, page in mem.pages.items():
            for off in range(4096):
                ga = a + off
                if site_addr <= ga < site_addr + 4:
                    continue
                orig = raw[ga - CP_BASE] if CP_BASE <= ga < CP_END else 0
                assert page[off] == orig, f"unexpected modification at {ga:#x}"

    # 1. Apply on stock -> DONE
    mem = _CpMem(raw)
    txt, bad = _run_cp_so(apply_so, mem)
    assert bad is None
    assert "DONE: " in txt
    assert_only_site_diff(mem, target_word)

    # 2. Idempotent re-apply -> NOTHING TO DO
    txt2, bad2 = _run_cp_so(apply_so, mem)
    assert bad2 is None
    assert "NOTHING TO DO" in txt2
    assert_only_site_diff(mem, target_word)

    # 3. Putback -> DONE, returns to stock
    txt3, bad3 = _run_cp_so(putback_so, mem)
    assert bad3 is None
    assert "DONE: " in txt3
    assert_only_site_diff(mem, stock_word)

    # 4. Idempotent re-putback -> NOTHING TO DO
    txt4, bad4 = _run_cp_so(putback_so, mem)
    assert bad4 is None
    assert "NOTHING TO DO" in txt4
    assert_only_site_diff(mem, stock_word)

    # 5. Foreign value at site -> refused cleanly, nothing written
    mem_foreign = _CpMem(raw)
    foreign = bytes([0xAA, 0xBB, 0xCC, 0xDD])
    mem_foreign.write(site_addr, foreign)
    txt5, bad5 = _run_cp_so(apply_so, mem_foreign)
    assert bad5 is None
    assert "nothing is written" in txt5
    assert mem_foreign.read(site_addr, 4) == foreign

    # 6. Corrupt each guard -> refused cleanly, nothing written
    for g in d["guards"]:
        gaddr = int(g["ram_address"], 16)
        gbytes = bytes.fromhex(g["bytes"])
        mem_bad = _CpMem(raw)
        mem_bad.write(gaddr, bytes([gbytes[0] ^ 0xFF]))
        txt6, bad6 = _run_cp_so(apply_so, mem_bad)
        assert bad6 is None
        assert "nothing is written" in txt6
        assert mem_bad.read(site_addr, 4) == stock_word


# ---------------- 4. CLI, desktop options, and launcher wiring ----------------

@pytest.mark.parametrize(
    "args,expected_steps",
    [
        ((True, False, False, False, False, True), ("NV16", "Y16")),
        ((False, False, False, False, False, True), ("Y17", "NV17")),
        ((True, True, False, False, True, True), ("NV16", "YL16")),
        ((False, True, False, False, True, True), ("YL17", "NV17")),
        ((True, False, True, False, False, False), ("NV16",)),
        ((True, False, False, True, False, False), ("Y16",)),
        ((True, False, False, False, True, False), ("LM16",)),
        ((True, False, False, True, True, False), ("YL16",)),
        ((False, False, True, True, True, False), ("YL17", "NV17")),
    ],
)
def test_nr_steps_matrix(args: tuple, expected_steps: tuple[str, ...]) -> None:
    assert fx2_apply.nr_steps(*args) == expected_steps


@pytest.mark.parametrize(
    "argv",
    [
        ["nr-off", "--selftest"],
        ["nr-putback", "--nr-off", "--lim28-off", "--selftest"],
        ["og2560", "--nr-off", "--lim28-off", "--dry-run"],
    ],
)
def test_fx2_apply_cli_offline(argv: list[str]) -> None:
    r = subprocess.run(
        [sys.executable, "-I", "-B", str(CT6 / "fx2_apply.py"), *argv],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert r.returncode == 0, r.stderr + "\n" + r.stdout
    assert "nothing was sent to any device" in r.stdout.lower()


def test_desktop_and_launchers_wired() -> None:
    raw = (ROOT / "desktop" / "kit_options.json").read_bytes()
    assert b"\r" not in raw
    opts = json.loads(raw.decode("utf-8"))
    action_args = [tuple(a["args"]) for a in opts["actions"]]
    assert ("nr-off",) in action_args
    assert ("nr-putback",) in action_args
    assert ("nr-off", "--nr-off", "--lim28-off") in action_args
    assert ("nr-putback", "--nr-off", "--lim28-off") in action_args
    for flag in ("--nr-off", "--nrv-off", "--nrs-off", "--lim28-off"):
        assert flag in opts["extra"]

    for stem in ("nr_off_apply", "nr_off_putback", "nr_off_all_apply", "nr_off_all_putback"):
        mac = ROOT / "macos" / f"{stem}.command"
        win = ROOT / "windows" / f"{stem}.cmd"
        lin = ROOT / "linux" / f"{stem}.sh"
        assert mac.is_file() and os.access(mac, os.X_OK), f"{mac} must exist and be +x"
        assert lin.is_file() and os.access(lin, os.X_OK), f"{lin} must exist and be +x"
        assert win.is_file()
        assert 'run.sh" apply nr-' in mac.read_text()
        assert 'fx2_apply.py" nr-' in lin.read_text()
        assert "fx2_apply.py\" nr-" in win.read_text()
