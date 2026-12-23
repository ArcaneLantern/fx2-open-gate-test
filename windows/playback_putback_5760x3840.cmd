@echo off
set "VERSION=1.1"
title FX2 open gate playback_putback_5760x3840 - kit %VERSION%
rem FX2 (firmware 1.01): put back playback_5760x3840 without a battery pull: the three instructions (PL30) first, then the player's instruction (PL20), then the encoder step (K20). Not run on a camera (built and emulated only). Switch on STILL. If a clip was played in that state, take the battery out for 10 seconds instead.
rem WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT: it keeps the encoder step (a mixed state: do not record in it).
rem Extra options are passed on: --dry-run  --selftest
cd /d "%~dp0"
echo ==== FX2 open gate playback_putback_5760x3840, kit %VERSION%: fx2_apply.py f058e83cda4a ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" putback-play57 %*
echo.
echo (FX2 open gate playback_putback_5760x3840, kit %VERSION%, finished)
pause
