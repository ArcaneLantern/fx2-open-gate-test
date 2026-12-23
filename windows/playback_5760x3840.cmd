@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 yanispap (contributor; see NOTICE)
rem Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit the author above, Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=1.4"
title FX2 open gate playback_5760x3840 - kit %VERSION%
rem FX2 (firmware 1.01): IN-CAMERA PLAYBACK OF 10-BIT 5760x3840 (5.7K) CLIPS: the encoder step K19, one instruction of the player (PL19) and three of the camera's video code (PL29, for the error at the end of the clip). What has run on a camera is in README.md, "In-camera playback of 5.7K clips": read it first. STILL ONLY: do not enter MOVIE and do not record while it is applied; finish with a 10-second battery pull. Use a spare, backed-up card. Keep off it: 8-bit 5.7K clips, 5.7K clips made with --no-meta, 5760x4224 clips. Never use Recover Image DB with 5.7K clips.
rem WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT: it keeps the encoder step (a mixed state: do not record in it).
rem Extra options are passed on: --dry-run  --selftest
cd /d "%~dp0"
echo ==== FX2 open gate playback_5760x3840, kit %VERSION%: fx2_apply.py 539e9673c9b4 ====
echo FX2 open gate test kit %VERSION% (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" play57 %*
echo.
echo (FX2 open gate playback_5760x3840, kit %VERSION%, finished)
pause
