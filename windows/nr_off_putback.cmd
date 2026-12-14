@echo off
set "VERSION=1.1"
title FX2 nr off putback - kit %VERSION%
rem FX2 (firmware 1.01): restore temporal 3DNR (NV17) and spatial NR (Y17) to stock.
cd /d "%~dp0"
echo ==== FX2 nr off putback, kit %VERSION% ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" nr-putback %*
echo.
echo (FX2 nr off putback, kit %VERSION%, finished)
pause
