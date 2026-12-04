#!/bin/bash
# FX2 1.01 (LOCAL, 2026-12-04): the De-Squeeze Display menu (kit 1.0, U37, dsqmenu_fx2_v1) on its own, on top of an open gate that is
# already applied (by the start-up loader or a launcher): MENU > Display Option > De-Squeeze Display then offers 3:2, 2:1, 2.25:1,
# 2.39:1, 2.55:1 and 1.33V / 1.5V / 1.6V / 1.7V. RAN ON THIS FX2 2026-12-04 (DONE, after the loader's og57) and the menu SURVIVED a
# switch-off and switch-on with the battery in (appFw.so lives in the camera application, which the power switch keeps): run it once
# per battery change. The start-up loader cannot apply it (U37 makes a code block inside the camera application). RAM only: a battery pull undoes it, but Sony's own
# De-Squeeze Display setting is set to Off the first time the new menu is used, and that one setting stays (README, "The De-Squeeze
# Display menu"). Camera on STILL, USB in (Mass Storage). Undo: open_gate_putback_3840x2560_dsq_menu (set the menu to 3:2 first) or a
# battery pull (10 s, USB unplugged).
cd "$(dirname "$0")" || exit 1
exec "$PWD/run.sh" run U37 --go --writes-memory --firmware-shown 1.01 "$@"
