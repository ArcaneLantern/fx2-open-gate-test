#!/bin/bash
# FX2 (firmware 1.01): put back playback_5760x3840 without a battery pull: the three instructions (PL30) first, then the player's instruction (PL20), then the encoder step (K20). Not run on a camera (built and emulated only). Switch on STILL. If a clip was played in that state, take the battery out for 10 seconds instead.
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT on the FX2: it keeps the encoder step (a mixed state: do not record in it).
cd "$(dirname "$0")" || exit 1
VERSION="1.4"
printf '\033]0;%s\007' "FX2 open gate playback_putback_5760x3840 - kit $VERSION"
echo "==== FX2 open gate playback_putback_5760x3840, kit $VERSION: fx2_apply.py 1d0a2fd3c43e ===="
exec "$PWD/run.sh" apply putback-play57 "$@"
