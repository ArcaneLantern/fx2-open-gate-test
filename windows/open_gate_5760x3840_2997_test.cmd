@echo off
set "VERSION=1.1"
title FX2 open gate open_gate_5760x3840_2997_test - kit %VERSION%
rem FX2 (firmware 1.01): THE 5760x3840 (5.7K) STATE AT 29.97p, NTSC ONLY. NOT YET RUN ON AN FX2 (offline-emulated only). As open_gate_5760x3840_test, with the sensor step NP5 (mode 0x880 on NTSC) and the encoder step NP19 (K19 and the 29.97p record settings). XAVC S 4K, 30p (29.97p), VFR off: set it before the battery pull, and no other frame rate while it is applied. FIRST, on the stock camera: MOVIE at XAVC S 4K 30p, then dump_info; its resize view line must say mode 0x880, else stop. THE RISK: the sensor read-out leaves about 18 of the frame's 2400 line periods free, so the picture may be cut or torn, or the camera may stop or restart by itself; a battery pull restores stock. SteadyShot Off. A V90 SD card or CFexpress Type A. Start from a cold boot on STILL. Refuses on a camera set to PAL. Please report: the check folder (camera_private), the clip's MediaInfo, whether the frame is whole, dropped or duplicated frames.
rem WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT: it keeps the encoder step (a mixed state not to record in).
rem Extra options are passed on, e.g.  --dsq-menu  --movie-check  --dry-run  --selftest
cd /d "%~dp0"
echo ==== FX2 open gate open_gate_5760x3840_2997_test, kit %VERSION%: fx2_apply.py 285d84c6ab6a, De-Squeeze menu (--dsq-menu) dsqmenu_fx2_v1 e8737c57dc2a ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" og57_30 %*
echo.
echo (FX2 open gate open_gate_5760x3840_2997_test, kit %VERSION%, finished)
pause
