#!/bin/bash
# FX2 (firmware 1.01): unlock third-party battery % display and skip repeated caution #0x462 (BP37, battpct_fx2_v1).
# OFFLINE-EMULATED ONLY - NOT YET RUN ON PHYSICAL HARDWARE.
cd "$(dirname "$0")" || exit 1
VERSION="1.1"
printf '\033]0;%s\007' "FX2 battpct apply - kit $VERSION"
echo "==== FX2 battpct apply, kit $VERSION ===="
exec "$PWD/run.sh" apply battpct "$@"
