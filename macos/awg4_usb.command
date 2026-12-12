#!/bin/bash
# FX2 1.01 (LOCAL, 2026-12-07): ARRI Wide Gamut 4 in place of S-Gamut3.Cine, over USB, RAM write (C16, awg4_fx2_v1: the 13 white-balance
# matrices of table A in backup block 0x02a4000d, 39 words at 0x163FBCC). S-Gamut3 is untouched.
# Camera on 23.98p, STILL mode, USB in (Mass Storage). C16 refuses unless table A holds the stock S-Gamut3.Cine values and its 7 guards match.
# The picture may only change once the camera recomputes its matrix: in MOVIE, switch the gamut to S-Gamut3 and back to S-Gamut3.Cine,
# or change the white balance and back.
# Undo: awg4_undo_usb (C17). A power-off may NOT undo it: table A is in a backup block that the camera may save to flash.
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run C16 --go --writes-memory --firmware-shown 1.01 "$@"
