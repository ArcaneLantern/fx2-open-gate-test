@echo off
set "VERSION=1.1"
title FX2 nr off all apply - kit %VERSION%
rem FX2 (firmware 1.01): disable temporal 3DNR (NV16), spatial NR, and high-ISO LIM28 limiter (YL16) in video.
rem OFFLINE-EMULATED ONLY — NOT YET TESTED ON PHYSICAL HARDWARE.
cd /d "%~dp0"
echo ==== FX2 nr off all apply, kit %VERSION% ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" nr-off --nr-off --lim28-off %*
echo.
echo (FX2 nr off all apply, kit %VERSION%, finished)
pause
