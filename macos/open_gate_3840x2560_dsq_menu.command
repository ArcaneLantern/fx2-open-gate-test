#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 leogenot (contributor; see NOTICE)
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# FX2 (firmware 1.01): THE 3840x2560 OPEN GATE WITH THE DE-SQUEEZE DISPLAY MENU: open_gate_3840x2560_test plus one more step (U37, dsqmenu_fx2_v1): MENU > Display Option > De-Squeeze Display with 3:2, 2:1, 2.25:1, 2.39:1, 2.55:1 and 1.33V / 1.5V / 1.6V / 1.7V (for a lens turned 90 degrees), in movie and on stills (one setting for both), on a custom key. Set Sony's own De-Squeeze Display Off first: if it is on, the first choice in the new menu sets it to Off through Sony's own code (that one setting stays Off after a battery pull). NTSC or PAL as the check reads it. Start from a cold boot on STILL. The menu step is NOT YET RUN ON AN FX2 (the A7 IV's build with seven choices works on an A7 IV).
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT on the FX2: it keeps the encoder step (a mixed state not to record in).
cd "$(dirname "$0")" || exit 1
VERSION="1.4"
printf '\033]0;%s\007' "FX2 open gate open_gate_3840x2560_dsq_menu - kit $VERSION"
echo "==== FX2 open gate open_gate_3840x2560_dsq_menu, kit $VERSION: fx2_apply.py ab3ccea9e3c6, De-Squeeze menu (--dsq-menu) dsqmenu_fx2_v1 e8737c57dc2a ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
exec "$PWD/run.sh" apply og2560 --dsq-menu "$@"
