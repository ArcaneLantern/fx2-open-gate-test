@echo off
set "VERSION=1.4"
title FX2 backup copy - kit %VERSION%
rem FX2 (firmware 1.01): read-only copy of the camera's settings backup /setting/Backup.bin, which the FX2 emulator needs.
rem READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
rem PRIVATE: Backup.bin holds the camera's serial number, MAC addresses, Wi-Fi password and names. Never send it or post it in an issue.
cd /d "%~dp0"
echo ==== FX2 backup copy (read-only), kit %VERSION% ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
set /p FWV=Firmware version shown in the camera's menu (Setup, Version), e.g. 1.01:
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_run.py" backup --go --firmware-shown %FWV% %*
echo.
echo Backup.bin is in windows\camera_private (newest folder). It is PRIVATE: keep it for the emulator, do not send that folder to anyone.
pause
