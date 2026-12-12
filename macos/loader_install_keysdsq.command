#!/bin/bash
# FX2 (firmware 1.01): START-UP LOADER with the plan keysdsq (LOCAL, 2026-12-10; changed 2026-12-11). NO SETTINGS.TXT NEEDED: trigger=keys
# is baked into the install. At every power-on (with an SD card in) the camera is put back to stock, then the key watcher X31 waits:
#   * C1 = 5.7K open gate (2 s hold in STILL).   C2 = ARRI LogC4 + AWG4 (2 s hold).   C3 = RED Log3G10 + REDWideGamutRGB (2 s hold).
#   * Hold the same key again = back to stock. X31 fires only in STILL.
# 2026-12-11: the de-squeeze menu (U37) and the C1 double-tap were dropped: U37 refused when run from the loader and sent the gate back
# to stock. Assign C1/C2/C3 to "Not set" in Sony's custom-key menu so the hold does nothing else.
# EXPERIMENTAL, firmware 1.01 only. WRITES THE CAMERA'S FLASH: a battery change does not undo it; loader_uninstall does.
# If step 1 says VERDICT NOT READY: battery out, SD cards out, power on in STILL, then run this again.
cd "$(dirname "$0")" || exit 1
echo "THIS CHANGES THE CAMERA'S FLASH. A battery change does not undo it; loader_uninstall does."
read -r -p "Type FLASH to go on: " OK
[ "$OK" = FLASH ] || { echo "Nothing was sent."; read -r -p "Press Return to close. "; exit 1; }
read -r -p "Firmware version shown in the camera's menu (Setup, Version), e.g. 1.01: " FWV
exec "$PWD/run.sh" batch loader_install_keysdsq --go --writes-flash --firmware-shown "$FWV" "$@"
