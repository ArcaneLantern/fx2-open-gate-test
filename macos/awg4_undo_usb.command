#!/bin/bash
# FX2 1.01 (LOCAL, 2026-12-07): put back the stock S-Gamut3.Cine matrices after C16 (C17, awg4_fx2_v1), over USB, RAM write.
# Camera on 23.98p, STILL mode, USB in (Mass Storage). C17 refuses unless table A holds exactly the AWG4 values and the 7 guards match.
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run C17 --go --writes-memory --firmware-shown 1.01 "$@"
