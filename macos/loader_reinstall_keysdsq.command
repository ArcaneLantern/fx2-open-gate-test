#!/bin/bash
# FX2 (firmware 1.01): REINSTALL the start-up loader, plan keysdsq (LOCAL, 2026-12-11, stability build). Same keys as loader_install_keysdsq:
#   * C1 = 5.7K open gate, C2 = ARRI LogC4 + AWG4, C3 = RED Log3G10 + REDWideGamutRGB: each a 2 s hold in STILL; hold again = back to stock.
#   * 2026-12-11: the keys do nothing in MOVIE or playback (free for the camera's own settings while filming).
#   * 2026-12-11: a key action that fails part-way puts back exactly what it applied, shows C1 FAILED: GATE OFF (or C2/C3 ...), and the
#     key watch goes on. The SD card out = everything back to stock at power-on (keysdsq was missing from that list).
# BEFORE THIS: run loader_off.command, then take the battery out for 10 s and power on in STILL. With the hook off nothing runs at power-on,
# so the camera comes up stock and the read-only check (step 1) passes. This plan installs, then switches the hook on again (W59).
# EXPERIMENTAL, firmware 1.01 only. WRITES THE CAMERA'S FLASH: a battery change does not undo it; loader_uninstall does.
cd "$(dirname "$0")" || exit 1
echo "Before this: loader_off.command, then battery out 10 s, power on in STILL."
echo "THIS CHANGES THE CAMERA'S FLASH. A battery change does not undo it; loader_uninstall does."
read -r -p "Type FLASH to go on: " OK
[ "$OK" = FLASH ] || { echo "Nothing was sent."; read -r -p "Press Return to close. "; exit 1; }
read -r -p "Firmware version shown in the camera's menu (Setup, Version), e.g. 1.01: " FWV
exec "$PWD/run.sh" batch loader_reinstall_keysdsq --go --writes-flash --firmware-shown "$FWV" "$@"
