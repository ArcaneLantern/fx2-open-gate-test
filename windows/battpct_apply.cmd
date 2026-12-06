@echo off
set "VERSION=1.1"
title FX2 battpct apply - kit %VERSION%
rem FX2 (firmware 1.01): unlock third-party battery % display and skip repeated caution #0x462 (BP37, battpct_fx2_v1).
cd /d "%~dp0"
echo ==== FX2 battpct apply, kit %VERSION% ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" battpct %*
echo.
echo (FX2 battpct apply, kit %VERSION%, finished)
pause
