#!/bin/bash
# FX2 1.01 (LOCAL, 2026-12-04): add the 1.6x anamorphic preview on its own, after an open gate apply: J16 makes De-Squeeze Display 1.3x
# show 2.40:1 (a 3:2 frame through a 1.6x anamorphic lens). It refuses unless the screen step S16 is already in place, and replaces
# nothing else: use it instead of A16 (1.5x), not on top of it. Display only.
# Camera on STILL, USB in (Mass Storage). Undo: J17 (back to 1.95:1) or a cold boot (battery out 10 s, USB unplugged).
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run J16 --go --writes-memory --firmware-shown 1.01 "$@"
