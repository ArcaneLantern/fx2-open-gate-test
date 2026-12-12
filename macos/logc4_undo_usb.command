#!/bin/bash
# FX2 1.01 (LOCAL draft, 2026-12-06): put back the S-Log3 gamma records after R16 (R17), over USB, RAM only. On a stock camera it writes nothing.
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run R17 --go --writes-memory --firmware-shown 1.01 "$@"
