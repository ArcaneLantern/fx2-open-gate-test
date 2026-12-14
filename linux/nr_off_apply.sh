#!/bin/bash
# FX2 (firmware 1.01): disable temporal 3DNR (NV16) and spatial NR (Y16) in coprocessor RAM.
# OFFLINE-EMULATED ONLY - NOT YET RUN ON PHYSICAL HARDWARE.
cd "$(dirname "$0")" || exit 1
VERSION="1.1"
printf '\033]0;%s\007' "FX2 nr off - kit $VERSION"
echo "==== FX2 nr off, kit $VERSION ===="
if [ -x "$PWD/run.sh" ]; then
  exec "$PWD/run.sh" apply nr-off "$@"
fi
PY="$PWD/.venv/bin/python"
[ -x "$PY" ] || PY=python3
exec "$PY" -I -B "$PWD/../windows/tools/camera_tests/CT6_memory_read_check/fx2_apply.py" nr-off "$@"
