#!/bin/bash
# FX2 (firmware 1.01): restore temporal 3DNR (NV17), spatial NR, and LIM28 limiter (YL17) to stock.
cd "$(dirname "$0")" || exit 1
VERSION="1.1"
printf '\033]0;%s\007' "FX2 nr off all putback - kit $VERSION"
echo "==== FX2 nr off all putback, kit $VERSION ===="
if [ -x "$PWD/run.sh" ]; then
  exec "$PWD/run.sh" apply nr-putback --nr-off --lim28-off "$@"
fi
PY="$PWD/.venv/bin/python"
[ -x "$PY" ] || PY=python3
exec "$PY" -I -B "$PWD/../windows/tools/camera_tests/CT6_memory_read_check/fx2_apply.py" nr-putback --nr-off --lim28-off "$@"
