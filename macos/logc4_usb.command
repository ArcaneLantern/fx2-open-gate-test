#!/bin/bash
# FX2 1.01 (LOCAL draft, 2026-12-06): ARRI LogC4 in place of S-Log3, over USB, RAM only (R16, logc4_fx2_v1: 903 words of the 7 S-Log3 gamma records).
# Camera on 23.98p, Picture Profile gamma S-Log3, USB in (Mass Storage). R16 refuses unless the records are stock S-Log3 and its 36 guards match.
# The picture may only change after the camera rebuilds its curve: if it doesn't, switch the Picture Profile away from S-Log3 and back.
# Undo: logc4_undo_usb (R17) or a power-off.
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run R16 --go --writes-memory --firmware-shown 1.01 "$@"
