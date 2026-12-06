#!/bin/bash
# FX2 (firmware 1.01): disable temporal 3DNR (NV16) and spatial NR (Y16) in video.
# OFFLINE-EMULATED ONLY — NOT YET TESTED ON PHYSICAL HARDWARE.
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock.
cd "$(dirname "$0")" || exit 1
VERSION="1.1"
printf '\033]0;%s\007' "FX2 nr off apply - kit $VERSION"
echo "==== FX2 nr off apply, kit $VERSION ===="
exec "$PWD/run.sh" apply nr-off "$@"
