@echo off
rem FX2 (firmware 1.01): DIAGNOSTIC TEST 2 (second kit): the raw write buffer and the full-height sensor step only (the A7 IV's two-step squeezed baseline). With --movie-check, one read-only dump on MOVIE afterwards. Start from a cold boot on STILL.
rem WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT: it keeps the encoder step (a mixed state not to record in).
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\fx2_apply.py" test2 %*
echo.
pause
