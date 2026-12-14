#!/bin/bash
# FX2 (firmware 1.01): put back the 5760x3840 (5.7K) state at 29.97p (open_gate_5760x3840_2997_test), whole or part-way, without a cold boot: screen, encoder side, output side, sensor step, raw write buffer. NTSC only. NOT YET RUN ON AN FX2 (offline-emulated only); a battery pull (10 seconds) does the same job.
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT on the FX2: it keeps the encoder step (a mixed state not to record in).
cd "$(dirname "$0")" || exit 1
VERSION="1.1"
printf '\033]0;%s\007' "FX2 open gate open_gate_putback_5760x3840_2997 - kit $VERSION"
echo "==== FX2 open gate open_gate_putback_5760x3840_2997, kit $VERSION: fx2_apply.py 285d84c6ab6a, De-Squeeze menu (--dsq-menu) dsqmenu_fx2_v1 e8737c57dc2a ===="
exec "$PWD/run.sh" apply putback-57_30 "$@"
