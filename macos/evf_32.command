#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 leogenot, yanispap (contributors; see NOTICE)
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
VERSION="1.4"
export KIT_LAUNCHER="FX2 evf 32" KIT_VERSION="$VERSION"
printf '\033]0;%s\007' "FX2 evf 32 - kit $VERSION"
echo "==== FX2 evf 32, kit $VERSION ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
# FX2 1.01 (LOCAL, 2026-11-28): the viewfinder at 3:2, after an open gate apply: E16 makes De-Squeeze Display 1.3x show 1.5:1, so with
# 1.3x set the 4:3 viewfinder shows the whole open-gate frame at its true 3:2 shape (and the rear screen stays 3:2). Display only.
# It refuses unless the screen step S16 is in place. Use E16 or A16 (desqueeze_15x), not both: they change the same two words.
# Camera on STILL or MOVIE, USB in (Mass Storage). Undo: E17 (back to 1.95:1) or a cold boot (battery out 10 s, USB unplugged).
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run E16 --go --writes-memory --firmware-shown 1.01 "$@"
