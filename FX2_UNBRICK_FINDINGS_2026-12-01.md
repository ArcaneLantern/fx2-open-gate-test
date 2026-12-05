# FX2 unbrick — state at 2026-12-01

Sony ILME-FX2, firmware 1.01, boot-looping since 2026-11-28 07:09Z after ArcaneLantern `loader_install_57k` wrote `/etc/ld.so.preload` → `/etc/fx2boot/fx2hook.so` on flash. The hook's `boot_start()` uses `CLOCK_MONOTONIC − uptime`, which underflows, so every program the camera starts claims a "new boot" and spawns a helper → boot loop. USB mass-storage (0x054c:0x0f47) never enumerates long enough for the kit's uninstall command (W41) to land. Camera menu reachable briefly but `Reset` freezes it.

## Route taken

Used the DavidBuchanan314/ILCE-7M4-RE repo. The FX2's main AP is the same CXD90057 "Mira" as the A7 IV, so the repo's Pico-based bootrom serial-boot loader and fastboot payload target the same silicon.

1. Built the Pico firmware (`tools/uart_boot`) for a Bicool Raspberry Pi Pico (FQBN `rp2040:rp2040:rpipico`, `-DOPEN_DRAIN`). Pin remap in `uart_boot.ino`: `MULTI_RX 29 → MULTI_RX 1`, because the standard Pico board doesn't expose GP29 on a header.
2. Built the fastboot payload (`payloads/fastboot`) with `aarch64-elf-gcc 16.2.0`. Size: 40740 bytes.
3. Flashed Pico with `picotool load -f uart_boot.ino.uf2` (couldn't drag-and-drop to `/Volumes/RPI-RP2` — macOS 26 "Allow Accessories" blocked the FAT mount with DiskManagement error 49668).
4. Pushed payload: `python3 scripts/push_payload.py -p /dev/tty.usbmodem111101 payloads/fastboot/build/fastboot.bin`. Camera must be powered OFF when pushing — any other state produces `Error: b'carrier off'`.
5. On success the payload UART prints:
   ```
   [cetus] hello uart!
   [mira] cetus payload up
   [mira] mmc init
   [mira] mmc ready
   [mira] usb phy
   [mira] dwc3 core up
   [mira] fastboot ready
   ```
6. Camera enumerates on USB-C as `ILCE-7M4` (VID 0x18D1 / PID 0x4EE0, iProduct "ILCE-7M4", iSerialNumber "ILCE7M4-fastboot", class `0xFF/0x42/0x03`).
7. macOS fastboot CLI 37.0.1 returns empty on `fastboot devices` even for the properly-descriptored device (likely a macOS 26 USB access issue, not the descriptors). Workaround: a minimal libusb client that opens the interface directly. Script: `fb.py` (uses `pyusb`). Needs `sudo` so the kernel releases the interface.

## Findings via fastboot payload

```
oem help          # read-only: peek/poke/exec, partition list + dump, dumpbrom
oem partition     # 21 partitions, the relevant ones:
                  #   nflasha7  ext2 16 MB  stub rootfs (bin, lib, sbin, etc — all empty dirs)
                  #   nflasha10 fat 12 MB   writable /etc (hook lives here)
                  #   nflasha15 ext2 583 MB /usr-equivalent (bin, lib, kmod, codec)
                  #   nflasha16 ext2 26 MB  encrypted, unknown contents
```

All partitions dumped via `oem partition dump <name> <off_sec> <sz_sec>` → `upload` (fastboot protocol opcode; the CLI's `get_staged` wraps this). The payload decrypts user-area partitions with hardcoded A7 IV AES-XTS keys (confirmed by A to be the same for FX2). nflasha7/15 came back clean ext2. nflasha16 came back high-entropy — tried local re-decryption with the same keys, tweak = 0 and tweak = physical start sector (0x2db800), still gibberish. Not needed for the unbrick — the hook is on nflasha10.

## nflasha10 contents

FAT12, 12 MB, 24576 sectors, mkdosfs origin, OEM "mkdosfs", sectors/cluster 32.

Top-level:
```
hosts, passwd, services, protocols, nsswitch.conf, resolv.conf, toprc, regroot.pem,
config.spec_hosts, pam.d/, ssh/, run/, log/, images/, lib/, jiritsu/,
fx2boot/              <- hook library and scripts
ld.so.preload (24B)   <- /etc/fx2boot/fx2hook.so
```

Confirmed via kit's own source (`ArcaneLantern/FX2_Report/sdboot_test/REAL_LOADER_DESIGN.md`):
> "/etc/ld.so.preload on the FX2 (nflasha10, rw) loads an arbitrary library into processes at boot"

## Patch

`nflasha10_patched.bin` = `nflasha10.bin` with `ld.so.preload` deleted via `mtools mdel -i nflasha10.bin ::/ld.so.preload`. Exactly 4 bytes differ, all FAT-standard deletion markers:

| offset | orig | new | role |
|---|---|---|---|
| 0x549 | 0xF0 | 0x00 | FAT12 chain terminator for ld.so.preload cluster → free |
| 0x54A | 0xFF | 0x00 | FAT12 (same cluster entry, continuation of 12-bit field) |
| 0xD20 | 0x41 | 0xE5 | LFN entry sequence byte → 0xE5 "deleted" marker |
| 0xD40 | 0x4C | 0xE5 | SFN entry first byte → 0xE5 "deleted" marker |

`fsck_msdos -n` passes:
- Original: 54 files, 207 clusters used, 3312 KiB free, 1 orphan cluster warning (pre-existing).
- Patched: 53 files, 208 clusters used (+1 free), 3328 KiB free (+16 KiB = 1 cluster × 32 sectors × 512 B), same orphan warning.

## Remaining blocker

`oem help` lists NO write command. No `partition flash`, no `erase`, no `write`. Standard Android-fastboot protocol has top-level `download:<size>` + `flash:<partition>` — the payload MAY or MAY NOT handle these even though they're not in the OEM help. Flashing nflasha10 with a bad image is unrecoverable (no signature check on eMMC; a wrong write bricks at a level only this same route can fix).

Pending: ask A (ArcaneLantern) whether the ILCE-7M4-RE payload accepts `fastboot flash nflasha10 <img>`, or whether we need a different write path (an extended payload, or `exec:<addr>` with a stub using the SDHCI registers).

Second opinion request: is the 4-byte patch correct? Is the expectation "the payload may handle standard `flash`" reasonable, or is there a hidden gotcha (e.g., sector-encryption on write, size negotiation, partition offset)?

## Artifacts

In `ArcaneLantern/fx2-open-gate-test/dumps_2026-12-01/` (or scratchpad path listed below):
- `nflasha10.bin` — original 12 MB
- `nflasha10_patched.bin` — 4-byte patch
- `nflasha7_full.bin` — 16 MB stub rootfs
- `nflasha15.bin` — 583 MB /usr
- `fb.py` — libusb fastboot client (see `recovery_pico/`)
- `dump_partition.py` — chunked dump tool (16 MB chunks, sector offsets)
- `xts_decrypt.py` — AES-XTS decrypt helper (unused in final path; keys live in DavidBuchanan314/ILCE-7M4-RE, not here)

The reusable recipe and scripts are now in [RECOVERY_PICO.md](RECOVERY_PICO.md) and the [recovery_pico/](recovery_pico/) folder.
This findings doc is the dated, chronological account of the unbrick itself.
