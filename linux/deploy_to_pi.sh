#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 isaiahoadeoye-star (contributor; see NOTICE)
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the author above, Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
VERSION="1.4"
export KIT_LAUNCHER="FX2 deploy to pi" KIT_VERSION="$VERSION"
printf '\033]0;%s\007' "FX2 deploy to pi - kit $VERSION"
echo "==== FX2 deploy to pi, kit $VERSION ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
# Runs on the Mac. Copies this kit to the Pi and installs the dongle service there.
#   linux/deploy_to_pi.sh                 (Pi at pi@fx2gate.local)
#   linux/deploy_to_pi.sh user@host
# The Pi's own results (windows/camera_private) are never overwritten or deleted. Re-run after every kit update.
set -euo pipefail
HOST=${1:-pi@fx2gate.local}
KIT="$(cd "$(dirname "$0")/.." && pwd)"
echo "Copying the kit to $HOST:/opt/fx2-opengate/kit ..."
ssh "$HOST" 'sudo mkdir -p /opt/fx2-opengate/kit'
rsync -a --delete --rsync-path="sudo rsync" \
  --exclude '.git' --exclude '.venv' --exclude 'android' --exclude 'macos/FX2 Open Gate.app' --exclude 'macos/menubar' \
  --exclude 'windows/camera_private' --exclude '__pycache__' --exclude '.DS_Store' \
  "$KIT/" "$HOST:/opt/fx2-opengate/kit/"
echo "Installing on the Pi ..."
ssh -t "$HOST" 'sudo bash /opt/fx2-opengate/kit/linux/install_pi.sh'
