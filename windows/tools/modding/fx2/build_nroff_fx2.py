#!/usr/bin/env python3
"""Build nrvoff_fx2_v1, lim28off_fx2_v1, and nrslim28off_fx2_v1 designs, WORDS_H headers, and ELF helpers for FX2 1.01.

Follows the contributed nrsoff_fx2_v1 convention (coprocessor BSS flag words in
cpapp-b.bin, volatile RAM only; cold boot returns to stock).
OFFLINE-EMULATED ONLY — NOT YET TESTED ON PHYSICAL HARDWARE.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CT6_DIR = ROOT / "windows/tools/camera_tests/CT6_memory_read_check"
HELPER_DIR = CT6_DIR / "helper"
HELPER_FX2_DIR = CT6_DIR / "helper_fx2"
DESIGNS_DIR = ROOT / "windows/tools/modding/designs"

CPAPP_SHA256 = "eba723db657117a36d9593dacf640840aca893c0d6ee5d728de9d1996b8c5e29"
CP_BASE = 0x108000
CP_END_EXPECTED = 0x1351070

# Shared CAMNRS / LIM28 flag word at 0x1f43380 (block base 0x1f431f0 + 0x190):
# +0 SHD, +1 CAMNR (0x1f43381 = Y16/Y17), +2 YAP, +3 LIM28 (0x1f43383)
SITE_CAMNRS_WORD = 0x1F43380
# CamNrv flag byte 0x18f6385 = 0x18f62d8 + 0xad in 32-bit word 0x18f6384 (+1 byte)
SITE_CAMNRV_WORD = 0x18F6384

GUARDS_NRV = [
    (0x506FA6, bytes.fromhex("46f2d8225844c0f28f1292f8ad20"),
     "CamNrv reader: movw r2,#0x62d8; add r0,fp; movt r2,#0x18f; ldrb.w r2,[r2,#0xad]"),
    (0x18F6380, bytes.fromhex("00000000"), "adjacent BSS word before CamNrv flag word"),
    (0x18F6388, bytes.fromhex("00000000"), "adjacent BSS word after CamNrv flag word"),
]

GUARDS_LIM28 = [
    (0x9A8164, bytes.fromhex("43f2f016c0f2f416"),
     "MOVW/MOVT r6 = 0x1f431f0 in picture calculation 0x9a8142"),
    (0x3C4AE8, bytes.fromhex("9af89311012908bf0020"),
     "LIM28 gate: ldrb.w r1,[sl,#0x193]; cmp r1,#1; it eq; moveq r0,#0"),
    (0x1F43384, bytes.fromhex("00000000"), "adjacent BSS word after CAMNR/LIM28 flag word"),
]

GUARDS_NRSLIM28 = [
    (0x9A8164, bytes.fromhex("43f2f016c0f2f416"),
     "MOVW/MOVT r6 = 0x1f431f0 in picture calculation 0x9a8142"),
    (0x3B9E44, bytes.fromhex("d5e0069991f89111"),
     "CAMNRS::job_YC_CalcParam reading [r1, #0x191] (CamNrOnOff)"),
    (0x3C4AE8, bytes.fromhex("9af89311012908bf0020"),
     "LIM28 gate: ldrb.w r1,[sl,#0x193]; cmp r1,#1; it eq; moveq r0,#0"),
    (0x1F43384, bytes.fromhex("00000000"), "adjacent BSS word after CAMNR/LIM28 flag word"),
]

VARIANTS = [
    (
        "NV",
        "nrvoff_fx2_v1",
        "Temporal 3DNR bypass (CamNrv mode 1) in video (volatile RAM)",
        SITE_CAMNRV_WORD,
        "00000000",
        "00010000",
        "CamNrv flag word 0x18f6384: +1 byte (0x18f6385 = 0x18f62d8 + 0xad) 0 -> 1 forces CamNrv mode 1",
        GUARDS_NRV,
    ),
    (
        "LM",
        "lim28off_fx2_v1",
        "High-ISO LIM28 spatial clamping limiter bypass in video (volatile RAM)",
        SITE_CAMNRS_WORD,
        "00000000",
        "00000001",
        "LIM28 byte (+3 = 0x1f43383) 0 -> 1 on shared 32-bit flag word 0x1f43380",
        GUARDS_LIM28,
    ),
    (
        "YL",
        "nrslim28off_fx2_v1",
        "Spatial NR (CamNrOnOff) + high-ISO LIM28 bypass together on shared 32-bit flag word (volatile RAM)",
        SITE_CAMNRS_WORD,
        "00000000",
        "00010001",
        "CAMNR byte (+1 = 0x1f43381) = 1 and LIM28 byte (+3 = 0x1f43383) = 1 on shared 32-bit BSS word 0x1f43380",
        GUARDS_NRSLIM28,
    ),
]


def _fmt_c_bytes(data: bytes) -> str:
    padded = list(data) + [0] * (16 - len(data))
    return "{ " + ", ".join(f"0x{b:02x}" for b in padded) + " }"


def _fmt_c_u4(data: bytes) -> str:
    assert len(data) == 4
    return "{ " + ", ".join(f"0x{b:02x}" for b in data) + " }"


def verify_cpapp(cpapp_path: Path | None) -> None:
    if cpapp_path is None:
        return
    raw = cpapp_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != CPAPP_SHA256:
        raise SystemExit(f"cpapp-b.bin SHA-256 mismatch: got {sha}, expected {CPAPP_SHA256}")
    img_end = CP_BASE + len(raw)
    if img_end != CP_END_EXPECTED:
        raise SystemExit(f"Unexpected cpapp-b.bin end 0x{img_end:x}, expected 0x{CP_END_EXPECTED:x}")
    for _, design_name, _, site_addr, _, _, _, guards in VARIANTS:
        if site_addr < img_end:
            raise SystemExit(f"{design_name}: site 0x{site_addr:x} lies inside image (expected BSS >= 0x{img_end:x})")
        for gaddr, gbytes, note in guards:
            if gaddr < img_end:
                actual = raw[gaddr - CP_BASE:gaddr - CP_BASE + len(gbytes)]
                if actual != gbytes:
                    raise SystemExit(f"{design_name} guard mismatch at 0x{gaddr:x} ({note}): {actual.hex()} != {gbytes.hex()}")
            elif gbytes != b"\x00" * len(gbytes):
                raise SystemExit(f"{design_name} BSS guard at 0x{gaddr:x} must be zeros")


def write_outputs(sencore_path: Path | None = None, compile_so: bool = True) -> dict:
    cc = [
        sys.executable,
        "-m",
        "ziglang",
        "cc",
        "-target",
        "aarch64-linux-gnu",
        "-std=gnu11",
        "-O1",
        "-Wall",
        "-Wextra",
        "-Werror",
        "-fPIC",
        "-shared",
        "-nostdlib",
        "-ffreestanding",
        "-fno-stack-protector",
        "-fno-builtin",
        "-fno-asynchronous-unwind-tables",
        "-Wl,-soname,libJit.so",
        "-Wl,--no-undefined",
        "-Wl,-z,now",
        "-g0",
        "-s",
        "-Wl,-z,max-page-size=4096",
    ]

    pins = {}
    for prefix, design_name, title, site_addr, old_hex, new_hex, site_note, guards in VARIANTS:
        design = {
            "schema_version": 1,
            "design": design_name,
            "build": "fx2_101",
            "camera": "ILME-FX2 (FX2), firmware 1.01",
            "kind": "ram_words",
            "title": title,
            "status": "OFFLINE-EMULATED ONLY — NOT YET TESTED ON PHYSICAL HARDWARE",
            "persistent_writes": False,
            "artifact_sha256": {"cpapp-b.bin": CPAPP_SHA256},
            "sites": [
                {
                    "ram_address": f"0x{site_addr:x}",
                    "old": old_hex,
                    "new": new_hex,
                    "note": site_note,
                }
            ],
            "guards": [
                {
                    "ram_address": f"0x{gaddr:x}",
                    "bytes": gbytes.hex(),
                    "note": note,
                }
                for gaddr, gbytes, note in guards
            ],
            "restore": "put back word to 00000000, or a cold boot (battery out for 10 seconds)",
        }
        DESIGNS_DIR.mkdir(parents=True, exist_ok=True)
        (DESIGNS_DIR / f"{design_name}.json").write_text(json.dumps(design, indent=1) + "\n", encoding="utf8")

        header_name = f"expected_words_{design_name}.h"
        guard_rows = [
            f"    {{ 0x{gaddr:x}, {len(gbytes)}, {_fmt_c_bytes(gbytes)} }}, /* {note} */"
            for gaddr, gbytes, note in guards
        ]
        header_lines = [
            f"/* Generated by windows/tools/modding/fx2/build_nroff_fx2.py ({design_name}). Do not edit. */",
            f"/* cpapp-b.bin {CPAPP_SHA256[:16]}... (ILME-FX2 1.01), volatile RAM only. */",
            f'#define WORDS_DESIGN "{design_name}"',
            "struct ram_word { u32 address; u8 stock[4]; u8 changed[4]; };",
            "static const struct ram_word ram_words[] = {",
            f"    {{ 0x{site_addr:x}, {_fmt_c_u4(bytes.fromhex(old_hex))}, {_fmt_c_u4(bytes.fromhex(new_hex))} }},",
            "};",
            "struct ram_guard { u32 address; u32 len; u8 bytes[16]; };",
            "static const struct ram_guard ram_guards[] = {",
            *guard_rows,
            "};",
            "",
        ]
        (HELPER_DIR / header_name).write_text("\n".join(header_lines), encoding="utf8")

        if compile_so:
            if sencore_path is None or not sencore_path.is_file():
                raise SystemExit("libsencore.so path required for compilation (--sencore or FX2_SENCORE)")
            for lvl in (16, 17):
                step = f"{prefix}{lvl}"
                out = HELPER_FX2_DIR / f"libJit_fx2_{step}.so"
                subprocess.run(
                    cc + [f"-DLEVEL={lvl}", f'-DWORDS_H="{header_name}"', "readcheck.c", str(sencore_path), "-o", str(out)],
                    cwd=str(HELPER_DIR),
                    check=True,
                )
                b = out.read_bytes()
                pins[step] = {"file": out.name, "sha256": hashlib.sha256(b).hexdigest(), "size": len(b)}

    return {"cpapp_sha256": CPAPP_SHA256, "pins": pins}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build FX2 1.01 nrvoff, lim28off, and nrslim28off artifacts.")
    ap.add_argument("--cpapp", type=Path, default=None, help="Optional unpacked FX2 1.01 cpapp-b.bin path for byte verification")
    ap.add_argument("--sencore", type=Path, default=None, help="Unpacked FX2 1.01 libsencore.so path for linking helper ELFs")
    ap.add_argument("--no-compile", action="store_true", help="Skip ziglang compilation of helper .so files")
    args = ap.parse_args()

    cpapp = args.cpapp or (Path(os.environ["FX2_CPAPP"]) if os.environ.get("FX2_CPAPP") else None)
    sencore = args.sencore or (Path(os.environ["FX2_SENCORE"]) if os.environ.get("FX2_SENCORE") else None)
    verify_cpapp(cpapp)
    res = write_outputs(sencore_path=sencore, compile_so=not args.no_compile)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
