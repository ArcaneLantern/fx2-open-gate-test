#!/usr/bin/env python3
"""Build battpct_fx2_v1 design, PB_H header, and BP36/BP37/BP38 ELF helpers for ILME-FX2 1.01.

Unlocks battery percentage display and skips repeated caution #0x462 for non-InfoLITHIUM
batteries in appFw.so (PT_LOAD[0] RAM only; cold boot returns to stock).
OFFLINE-EMULATED ONLY — NOT YET RUN ON PHYSICAL HARDWARE.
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
HELPER_PP_DIR = CT6_DIR / "helper_pp"
HELPER_FX2_DIR = CT6_DIR / "helper_fx2"
DESIGNS_DIR = ROOT / "windows/tools/modding/designs"

DESIGN = "battpct_fx2_v1"
APPFW_SHA256 = "b111be7d3cc36bd031e8a67e36d2b870d6833c1c8326a5b26b72e1b38619a17f"

# (id, va, old_hex, new_hex, function, note)
# All addresses sit inside PT_LOAD[0] of appFw.so where va == file_off.
SITES = [
    ("PCT-using-1", 0x26FF818, "75804639", "15008052", "translator_battery_using::translate", "percentage_display: ldrb w21, [x3, #0x1a0] -> mov w21, #0"),
    ("PCT-using-2", 0x26FF8A8, "95224139", "15008052", "translator_battery_using::translate", "percentage_display: ldrb w21, [x20, #0x48] -> mov w21, #0"),
    ("PCT-sub-1", 0x26FFBD4, "76804639", "16008052", "translator_battery_sub::translate", "percentage_display: ldrb w22, [x3, #0x1a0] -> mov w22, #0"),
    ("PCT-sub-2", 0x26FFC40, "76204139", "16008052", "translator_battery_sub::translate", "percentage_display: ldrb w22, [x3, #0x48] -> mov w22, #0"),
    ("PCT-tot-1", 0x2700084, "80224139", "00008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w0, [x20, #0x48] -> mov w0, #0"),
    ("PCT-tot-2", 0x270008C, "80c24239", "00008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w0, [x20, #0xb0] -> mov w0, #0"),
    ("PCT-tot-3", 0x27000A8, "80224139", "00008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w0, [x20, #0x48] -> mov w0, #0"),
    ("PCT-tot-4", 0x27000B0, "81c24239", "01008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w1, [x20, #0xb0] -> mov w1, #0"),
    ("PCT-tot-5", 0x2700180, "80224139", "00008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w0, [x20, #0x48] -> mov w0, #0"),
    ("PCT-tot-6", 0x27001E4, "80224139", "00008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w0, [x20, #0x48] -> mov w0, #0"),
    ("PCT-tot-7", 0x2700354, "80224139", "00008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w0, [x20, #0x48] -> mov w0, #0"),
    ("PCT-tot-8", 0x2700364, "80c24239", "00008052", "translator_battery_total_amount::translate", "percentage_display: ldrb w0, [x20, #0xb0] -> mov w0, #0"),
    ("CTN-caution", 0x1E5F88C, "15004039", "35008052", "0x1e5f7a0", "caution #0x462 bypass: ldrb w21, [x0] -> mov w21, #1"),
]

GUARDS = [
    (0x0, "7f454c46020101030000000000000000", "ELF64 header magic"),
    (0x1E5F870, "a3e33694000040b91f04007101010054", "caution #0x462 pre-site guard"),
    (0x1E5F890, "e00313aab5020052fd1b4d94e00314aa", "caution #0x462 post-site guard"),
    (0x26FF804, "3f3c00b9e1040054607841b9e0030035", "translator_battery_using pre-site guard"),
    (0x26FFBC0, "f40303aaf92300f93f3c00b981030054", "translator_battery_sub pre-site guard"),
    (0x270006C, "800240b9816a40b90000010b604a00b9", "translator_battery_total_amount pre-site guard 1"),
    (0x2700340, "4d0000547f3201396933cf971f040071", "translator_battery_total_amount pre-site guard 2"),
]


def _fmt16(data: bytes) -> str:
    padded = list(data) + [0] * (16 - len(data))
    return "{ " + ", ".join(f"0x{b:02x}" for b in padded) + " }"


def verify_appfw(appfw_path: Path | None) -> None:
    if appfw_path is None:
        return
    raw = appfw_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != APPFW_SHA256:
        raise SystemExit(f"appFw.so SHA-256 mismatch: got {sha}, expected {APPFW_SHA256}")
    for va, ghex, note in GUARDS:
        want = bytes.fromhex(ghex)
        got = raw[va:va + len(want)]
        if got != want:
            raise SystemExit(f"guard mismatch at 0x{va:x} ({note}): {got.hex()} != {ghex}")
    for sid, va, old_hex, _, _, _ in SITES:
        want = bytes.fromhex(old_hex)
        got = raw[va:va + len(want)]
        if got != want:
            raise SystemExit(f"site {sid} mismatch at 0x{va:x}: {got.hex()} != {old_hex}")


def write_outputs(compile_so: bool = True) -> dict:
    DESIGNS_DIR.mkdir(parents=True, exist_ok=True)
    HELPER_PP_DIR.mkdir(parents=True, exist_ok=True)
    HELPER_FX2_DIR.mkdir(parents=True, exist_ok=True)

    design_doc = {
        "schema_version": 1,
        "design": DESIGN,
        "build": "fx2_101",
        "camera": "ILME-FX2 (FX2), firmware 1.01",
        "title": "Non-InfoLITHIUM battery percentage and caution bypass (volatile RAM)",
        "status": "OFFLINE-EMULATED ONLY — NOT YET RUN ON PHYSICAL HARDWARE",
        "scope": "Local NG-dependent percentage suppression and caution #0x462 read only. No authentication, charging, temperature or shutdown patch.",
        "target_library": "appFw.so",
        "persistent_writes": False,
        "artifact_sha256": {"appFw.so": APPFW_SHA256},
        "patches": [
            {
                "id": sid,
                "binary": "appFw.so",
                "kind": "code",
                "function": fn,
                "file_off": f"0x{va:x}",
                "va": f"0x{va:x}",
                "length": 4,
                "old": old_hex,
                "new": new_hex,
                "note": note,
            }
            for sid, va, old_hex, new_hex, fn, note in SITES
        ],
        "guards": [
            {
                "binary": "appFw.so",
                "file_off": f"0x{va:x}",
                "va": f"0x{va:x}",
                "length": 16,
                "bytes": ghex,
                "note": note,
            }
            for va, ghex, note in GUARDS
        ],
    }
    design_path = DESIGNS_DIR / f"{DESIGN}.json"
    design_path.write_text(json.dumps(design_doc, indent=1) + "\n", encoding="utf-8")

    n_s0 = len(GUARDS) + len(SITES)
    lines = [
        f"/* Generated by windows/tools/modding/fx2/build_battpct_fx2.py ({DESIGN}). Do not edit. */",
        f"/* appFw.so {APPFW_SHA256[:16]}... (ILME-FX2, firmware 1.01). */",
        f'#define PB_DESIGN "{DESIGN}"',
        '#define PB_LIB "appFw.so"',
        f"#define PB_N_S0 {n_s0}",
        "#define PB_N_DS 0",
        "#define PB_N_PTR 0",
        "#define PB_N_TREE 0",
        "#define PB_BLOCK_BYTES 0",
        "#define PB_MAX 32",
        f"static const struct pb_site pb_s0[{n_s0}] = {{",
    ]
    for va, ghex, note in GUARDS:
        gb = bytes.fromhex(ghex)
        lines.append(f"    {{ 0x{va:x}, {len(gb)}, 0, {_fmt16(gb)}, {_fmt16(b'')} }}, /* {note} */")
    for sid, va, old_hex, new_hex, _, _ in SITES:
        ob = bytes.fromhex(old_hex)
        nb = bytes.fromhex(new_hex)
        lines.append(f"    {{ 0x{va:x}, {len(ob)}, 1, {_fmt16(ob)}, {_fmt16(nb)} }}, /* {sid} */")
    lines += [
        "};",
        "static const struct pb_site pb_ds[1] = { { 0 } };",
        "static const u32 pb_ds_foff[1] = { 0 };",
        "static const struct pb_ptr pb_ptr[1] = { { 0 } };",
        "static const struct pb_treev pb_trees[1] = { { 0 } };",
        "static const u8 pb_block[1] = { 0 };",
    ]
    header_path = HELPER_PP_DIR / f"expected_pb_{DESIGN}.h"
    header_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    built = {}
    if compile_so:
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
        for lvl in (36, 37, 38):
            out_so = HELPER_FX2_DIR / f"libJit_fx2_BP{lvl}.so"
            cmd = [
                *cc,
                f"-DLEVEL={lvl}",
                f'-DPB_H="{header_path.name}"',
                "-I",
                str(HELPER_PP_DIR),
                str(HELPER_DIR / "readcheck.c"),
                "-o",
                str(out_so),
            ]
            subprocess.run(cmd, check=True)
            built[f"BP{lvl}"] = hashlib.sha256(out_so.read_bytes()).hexdigest()
    return built


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--appfw", type=Path, default=Path(os.environ["FX2_APPFW"]) if "FX2_APPFW" in os.environ else None)
    ap.add_argument("--no-compile", action="store_true")
    args = ap.parse_args()
    verify_appfw(args.appfw)
    built = write_outputs(compile_so=not args.no_compile)
    for k, sha in built.items():
        print(f"{k}: {sha}")


if __name__ == "__main__":
    main()
