#!/bin/bash
# FX2 (1.01): disable temporal 3DNR (YV16), spatial NR and high-ISO LIM28 limiter (YZ16) in video.
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock.
cd "$(dirname "$0")" || exit 1
VERSION="1.4"
printf '\033]0;%s\007' "FX2 open gate nr_off_all_apply - kit $VERSION"
exec "$PWD/run.sh" apply nr-off --nr-off --lim28-off "$@"
