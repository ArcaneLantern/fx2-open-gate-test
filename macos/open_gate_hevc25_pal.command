#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 leogenot (contributor; see NOTICE)
# Part of the FX2 open gate test kit, https://github.com/ArcaneLantern/fx2-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# FX2 (firmware 1.01): HEVC AT 25p FOR A PAL-SET FX2 (a contributor's pull request 19; ran on a PAL FX2, 2026-11-28): two instructions of the camera application's code change so that XAVC S 4K 25p 4:2:2 10-bit (140M) records HEVC (H.265) instead of AVC, on the camera's stock 3840x2160 picture. No open gate: it is the codec step alone. Do not use XAVC S 4K 24p at 200M or 280M while it is applied. PAL only.
# WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock. The power switch alone does NOT on the FX2: it keeps the encoder step (a mixed state not to record in).
cd "$(dirname "$0")" || exit 1
VERSION="1.4"
printf '\033]0;%s\007' "FX2 open gate open_gate_hevc25_pal - kit $VERSION"
echo "==== FX2 open gate open_gate_hevc25_pal, kit $VERSION: fx2_apply.py ab3ccea9e3c6, De-Squeeze menu (--dsq-menu) dsqmenu_fx2_v1 e8737c57dc2a ===="
echo "FX2 open gate test kit $VERSION (build 9bfdcfe4d638ff0aebefe4f1bc7fb27f) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
exec "$PWD/run.sh" apply hevc25 "$@"
