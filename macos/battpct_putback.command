#!/bin/bash
# FX2 (firmware 1.01): put back third-party battery % step (BP38, battpct_fx2_v1).
cd "$(dirname "$0")" || exit 1
VERSION="1.1"
printf '\033]0;%s\007' "FX2 battpct putback - kit $VERSION"
echo "==== FX2 battpct putback, kit $VERSION ===="
exec "$PWD/run.sh" apply battpct-putback "$@"
