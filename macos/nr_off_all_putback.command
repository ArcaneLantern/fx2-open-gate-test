#!/bin/bash
# FX2 (1.01): put temporal 3DNR (YV17), spatial NR and high-ISO LIM28 limiter (YZ17) back to stock.
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock.
cd "$(dirname "$0")" || exit 1
VERSION="1.2"
printf '\033]0;%s\007' "FX2 open gate nr_off_all_putback - kit $VERSION"
exec "$PWD/run.sh" apply nr-putback --nr-off --lim28-off "$@"
