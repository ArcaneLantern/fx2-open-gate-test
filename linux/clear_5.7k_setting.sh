#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# FX2 (firmware 1.01), with the Raspberry Pi dongle (README_PI.md): clear the scaler unit-count setting that the 5.7K, 6.9K and beyond-5.7K steps of kits
# before 1.4 left behind (UC16, units0_fx2_v1). The read-only check first, then one step: it writes 0 only if the byte reads 3; at 0 it says NOTHING TO DO.
# The camera SAVES this setting: afterwards switch it off with the POWER SWITCH (not by taking the battery out) and wait 10 seconds.
# Emulated; not yet run on a camera, and this script not yet run on a Pi. The cause was found by jeromykovatana (fx30-open-gate-test issue 31; see NOTICE).
#   on the Pi:                        sudo bash /opt/fx2-opengate/kit/linux/clear_5.7k_setting.sh [--dry-run | --selftest]
#   on the computer beside it:        linux/clear_5.7k_setting.sh user@host [--dry-run | --selftest]      (as deploy_to_pi.sh, which copies this kit there first)
VERSION="1.4"
export KIT_LAUNCHER="FX2 clear the saved 5.7K setting" KIT_VERSION="$VERSION"
printf '\033]0;%s\007' "FX2 clear the saved 5.7K setting - kit $VERSION"
echo "==== FX2 clear the saved 5.7K setting, kit $VERSION: fx2_apply.py 8353f74030cb ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
set -euo pipefail
BASE=${FX2_BASE:-/opt/fx2-opengate}
KIT=$BASE/kit
APPLY=$KIT/windows/tools/camera_tests/CT6_memory_read_check/fx2_apply.py
if [ ! -x "$BASE/venv/bin/python" ]; then                      # not on the Pi: run it there
  case "${1:-}" in *@*) HOST=$1; shift;; *) HOST=pi@fx2gate.local;; esac
  exec ssh -t "$HOST" sudo bash "$KIT/linux/clear_5.7k_setting.sh" "$@"
fi
[ -f "$APPLY" ] || { echo "The kit is not in $KIT: run linux/deploy_to_pi.sh first."; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "Run as root: sudo bash $0 $*"; exit 1; }
# The dongle service applies the open gate as soon as the camera is plugged in: stopped while this runs, started again at the end (it then waits for an unplug).
WAS=0
if systemctl is-active --quiet fx2-opengate.service; then WAS=1; systemctl stop fx2-opengate.service; fi
restart() { if [ "$WAS" -eq 1 ]; then systemctl start fx2-opengate.service; echo "The dongle service runs again: the next time the camera is plugged in, it applies the open gate."; fi; }
trap restart EXIT
"$BASE/venv/bin/python" -I -B "$APPLY" clear-57k-setting "$@"
