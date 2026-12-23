@echo off
set "VERSION=1.4"
title FX2 open gate nr_off_apply - kit %VERSION%
rem FX2 (1.01): disable temporal 3DNR (YV16) and spatial NR (Y16) in video.
rem WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" nr-off %*
echo.
echo (FX2 open gate nr_off_apply, kit %VERSION%, finished)
pause
