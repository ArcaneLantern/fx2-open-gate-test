#!/bin/bash
# FX2 (firmware 1.01): put back third-party battery % step (BP38, battpct_fx2_v1).
cd "$(dirname "$0")" || exit 1
VERSION="1.1"
printf '\033]0;%s\007' "FX2 battpct putback - kit $VERSION"
echo "==== FX2 battpct putback, kit $VERSION ===="
if [ -x "$PWD/run.sh" ]; then
  exec "$PWD/run.sh" apply battpct-putback "$@"
fi
PY="$PWD/.venv/bin/python"
[ -x "$PY" ] || PY=python3
exec "$PY" -I -B "$PWD/../windows/tools/camera_tests/CT6_memory_read_check/fx2_apply.py" battpct-putback "$@"
