#!/bin/bash
# FX2 (firmware 1.01): DIAGNOSTIC TEST 4 (third kit): test 3 plus the encoder side (the open gate without the screen step). With --movie-check, one read-only dump on MOVIE afterwards. Start from a cold boot on STILL.
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT on the FX2: it keeps the encoder step (a mixed state not to record in).
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" apply test4 "$@"
