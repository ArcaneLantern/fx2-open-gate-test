#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 isaiahoadeoye-star (contributor; see NOTICE)
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the author above, Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
VERSION="1.4"
export KIT_LAUNCHER="FX2 fetch results" KIT_VERSION="$VERSION"
printf '\033]0;%s\007' "FX2 fetch results - kit $VERSION"
echo "==== FX2 fetch results, kit $VERSION ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
# Runs on the Mac. Copies the Pi's apply logs and session folders into this kit (windows/camera_private_pi/), for bug reports.
#   linux/fetch_results.sh [user@host]
set -euo pipefail
HOST=${1:-pi@fx2gate.local}
KIT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$KIT/windows/camera_private_pi"
mkdir -p "$DEST/logs"
rsync -a --rsync-path="sudo rsync" "$HOST:/opt/fx2-opengate/kit/windows/camera_private/" "$DEST/"
rsync -a --rsync-path="sudo rsync" "$HOST:/var/log/fx2-opengate/" "$DEST/logs/"
echo "Copied to $DEST"
tail -n 8 "$DEST/logs/dongle.log" 2>/dev/null || true
