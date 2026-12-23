@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=1.4"
title FX2 open gate open_gate_6528x4288_pal - kit %VERSION%
rem FX2 (firmware 1.01): OPEN GATE BEYOND 5.7K FOR A PAL-SET FX2, 6528 x 4288, 28 MP, the largest that ran (output units 35.3 MB) (a contributor's pull request 18; ran on a PAL FX2, 2026-11-28): raw write buffer, the PAL sensor step, output size, encoder side with the MP4 headers, rear screen. XAVC S 4K 25p, 100M 4:2:0 8-bit; 300 Mbps in the file: a V90 SD card or CFexpress Type A. SteadyShot Off for a first run. PAL only. Do not change the file format or the frame rate while it is applied. Start from a cold boot on STILL.
rem WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT: it keeps the encoder step (a mixed state not to record in).
rem Extra options are passed on, e.g.  --ntsc  --pal  --dsq-menu  --movie-check  --replug  --dry-run  --selftest
cd /d "%~dp0"
echo ==== FX2 open gate open_gate_6528x4288_pal, kit %VERSION%: fx2_apply.py 539e9673c9b4, De-Squeeze menu (--dsq-menu) dsqmenu_fx2_v1 e8737c57dc2a ====
echo FX2 open gate test kit %VERSION% (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" og6528x4288 %*
echo.
echo (FX2 open gate open_gate_6528x4288_pal, kit %VERSION%, finished)
pause
