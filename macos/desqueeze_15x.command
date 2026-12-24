#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 leogenot, isaiahoadeoye-star (contributors; see NOTICE)
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
VERSION="1.4"
export KIT_LAUNCHER="FX2 desqueeze 15x" KIT_VERSION="$VERSION"
printf '\033]0;%s\007' "FX2 desqueeze 15x - kit $VERSION"
echo "==== FX2 desqueeze 15x, kit $VERSION ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
# FX2 1.01 (LOCAL, 2026-11-27): add the 1.5x anamorphic preview on its own, after an open gate apply: A16 makes De-Squeeze Display 1.3x
# show 2.25:1 (a 3:2 frame through a 1.5x anamorphic lens). It refuses unless the screen step S16 is already in place. Display only.
# Camera on STILL, USB in (Mass Storage). Undo: A17 (back to 1.95:1) or a cold boot (battery out 10 s, USB unplugged).
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run A16 --go --writes-memory --firmware-shown 1.01 "$@"
