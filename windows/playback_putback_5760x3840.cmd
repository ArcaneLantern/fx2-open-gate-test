@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 yanispap (contributor; see NOTICE)
rem Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit the author above, Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=1.4"
title FX2 open gate playback_putback_5760x3840 - kit %VERSION%
rem FX2 (firmware 1.01): put back playback_5760x3840 without a battery pull: the three instructions (PL30) first, then the player's instruction (PL20), then the encoder step (K20). Not run on a camera (built and emulated only). Switch on STILL. If a clip was played in that state, take the battery out for 10 seconds instead.
rem WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT: it keeps the encoder step (a mixed state: do not record in it).
rem Extra options are passed on: --dry-run  --selftest
cd /d "%~dp0"
echo ==== FX2 open gate playback_putback_5760x3840, kit %VERSION%: fx2_apply.py 539e9673c9b4 ====
echo FX2 open gate test kit %VERSION% (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" putback-play57 %*
echo.
echo (FX2 open gate playback_putback_5760x3840, kit %VERSION%, finished)
pause
