#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 leogenot (contributor; see NOTICE)
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# FX2 (firmware 1.01): THE 5760x3840 (5.7K) TEST: raw write buffer, the sensor step K5 (first scaler 5760x3840), four scaler units with a 30.8 MB output buffer and the output size 5760x3840 (K16), the encoder side at 300 Mbps on the 100M+ settings with I and P pictures only and the MP4 headers at 5760x3840 (K19), rear screen. With --movie-check, one read-only dump on MOVIE afterwards. XAVC HS 4K or XAVC S 4K, 23.98p; on a PAL-set camera the PAL step J5 and XAVC S 4K 25p. SteadyShot Off. A V90 SD card or CFexpress Type A. Start from a cold boot on STILL. NOT YET RUN ON AN FX2 (the A7 IV records 5760x3840 with these steps).
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT on the FX2: it keeps the encoder step (a mixed state not to record in).
cd "$(dirname "$0")" || exit 1
VERSION="1.4"
printf '\033]0;%s\007' "FX2 open gate open_gate_5760x3840_test - kit $VERSION"
echo "==== FX2 open gate open_gate_5760x3840_test, kit $VERSION: fx2_apply.py ab3ccea9e3c6, De-Squeeze menu (--dsq-menu) dsqmenu_fx2_v1 e8737c57dc2a ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
exec "$PWD/run.sh" apply og57 "$@"
