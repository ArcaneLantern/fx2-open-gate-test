#!/bin/bash
# FX2 (firmware 1.01): read-only copy of the camera's settings backup /setting/Backup.bin, which the FX2 emulator needs.
# READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
# PRIVATE: Backup.bin holds the camera's serial number, MAC addresses, Wi-Fi password and names. Never send it or post it in an issue.
cd "$(dirname "$0")" || exit 1
VERSION="1.4"
printf '\033]0;%s\007' "FX2 backup copy - kit $VERSION"
echo "==== FX2 backup copy, kit $VERSION (read-only) ===="
read -r -p "Firmware version shown in the camera's menu (Setup, Version), e.g. 1.01: " FWV
echo "Backup.bin goes to windows/camera_private (newest folder). It is PRIVATE: keep it for the emulator, do not send that folder to anyone."
exec "$PWD/run.sh" run backup --go --firmware-shown "$FWV" "$@"
