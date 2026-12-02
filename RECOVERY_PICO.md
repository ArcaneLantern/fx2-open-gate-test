# FX2 unbrick via Pico + ILCE-7M4-RE

**For an FX2 1.01 that boot-loops after a sdboot flash install.** The route proven here recovers a camera that cannot be reached
by the kit's `loader_uninstall` over USB (mass-storage never settles). It writes a 4-byte FAT12 edit to the loader's own
`/etc/ld.so.preload` entry on the writable `nflasha10` partition, so the next cold boot has no hook to load and the camera comes
up stock.

Recovery runs against the camera's main AP (Sony/Sanken CXD90057 "Mira"), the same silicon as the ILCE-7M4 / A7 IV. All credit
to [DavidBuchanan314/ILCE-7M4-RE](https://github.com/DavidBuchanan314/ILCE-7M4-RE) for the Pico bootrom loader, the fastboot
payload, and the partition keys. This document is the recipe as it ran on an FX2 1.01 on 2026-12-01.

## What the brick looked like

Shipped hook build 67eb240 `boot_start()` used `CLOCK_MONOTONIC − uptime`, which underflows on a warm resume. Every program the
camera started saw `power_on_number() == 0`, treated it as a fresh boot, and spawned a helper. The helpers raced, flooded, and
the camera restarted every ~20 s with USB mass-storage never settling long enough for the kit's W41 uninstall step to land. The
menu was reachable for a few seconds; the `Reset` setting froze it. Current HEAD source uses `/sys/kernel/debug/suspend_stats`
instead of `CLOCK_MONOTONIC`, so the underflow is gone from source — but any camera that was flashed with the 67eb240 build
needed a non-USB recovery route, and that's this one.

## Hardware

- Bicool (or any) **Raspberry Pi Pico** (RP2040)
- AliExpress **B03B 15-pin Sony Multi breakout** (item 1005012562204698, or equivalent) — gives soldered access to the Multi
  interface's camera UART, reset, and ground pins
- USB-C cable from camera to Mac (direct, not through a Studio Display or hub — chained enumeration breaks the fastboot phase)
- Battery, charged. Boot loops drain batteries fast: charge externally before and between attempts.

Wire Pico → Multi: `GP1 → cameraTX`, `GP28 → cameraRX`, `GP27 → reset`, `GND → GND`. (GP1 remap from the ILCE-7M4-RE default of
GP29, which the standard Pico board doesn't expose on its header.)

## Software build

### 1. Pico firmware (`tools/uart_boot` in ILCE-7M4-RE)

Arduino IDE / arduino-cli, FQBN `rp2040:rp2040:rpipico`, build flag `-DOPEN_DRAIN`. Before building, edit `uart_boot.ino`:
change `MULTI_RX 29` → `MULTI_RX 1` so the TX pin matches the wiring above. Build produces `uart_boot.ino.uf2`.

Flash with `picotool`:

```
picotool load -f uart_boot.ino.uf2
```

Drag-and-drop to `/Volumes/RPI-RP2` **does not work on macOS 26**: the "Allow Accessories" security prompt blocks the FAT mount
(DiskManagement error 49668). `picotool` works because it uses the RP2 USB bootloader directly, bypassing the mount.

### 2. Fastboot payload (`payloads/fastboot` in ILCE-7M4-RE)

Install cross-compiler: `brew install aarch64-elf-gcc` (tested with 16.2.0). Build with `make CROSS=aarch64-elf-`. Produces
`payloads/fastboot/build/fastboot.bin`, ~40 KB.

### 3. Mac-side tools (`recovery_pico/` in this repo)

Minimal libusb client plus dump/flash/decrypt helpers. Needs Python 3 and `pyusb` (install into a venv — Apple-silicon Homebrew
Python 3.15 works):

```
brew install libusb
python3 -m venv ~/opt/fx2venv
~/opt/fx2venv/bin/pip install pyusb pycryptodomex
```

Use the venv's Python for every `recovery_pico/` script. All scripts need `sudo` (macOS requires root for libusb to claim the
USB interface).

## Recovery procedure

### 1. Push the payload

Camera **OFF** (any other state produces `Error: b'carrier off'`), battery in and charged, Pico + Multi wired, USB-C to Mac
direct:

```
cd ILCE-7M4-RE
python3 scripts/push_payload.py -p /dev/tty.usbmodem111101 \
    payloads/fastboot/build/fastboot.bin
```

Success looks like:

```
[cetus] hello uart!
[mira] cetus payload up
[mira] mmc init
[mira] mmc ready
[mira] usb phy
[mira] dwc3 core up
[mira] fastboot ready
```

The camera enumerates on USB-C as VID `0x18D1`, PID `0x4EE0`, iProduct `ILCE-7M4`, iSerialNumber `ILCE7M4-fastboot`, class
`0xFF/0x42/0x03`. Yes, it calls itself ILCE-7M4 — the payload doesn't change identification strings for FX2.

### 2. Talk to fastboot

Android Fastboot CLI 37.0.1 on macOS 26 enumerates the device but can't claim it (`fastboot devices` returns empty). Use the
`fb.py` client in `recovery_pico/`:

```
sudo ~/opt/fx2venv/bin/python3 recovery_pico/fb.py -- oem help
```

`oem help` lists the payload's read-only side (peek, poke, exec, partition list + dump, dumpbrom, cetus bridge). The `flash`
and `download` commands exist at the top level of the fastboot protocol (NOT in `oem help`) and are what the recovery writes
with. The payload encrypts on the way in with the same AES-XTS keys as decrypt — the keys are in ILCE-7M4-RE and are shared
across Mira-class silicon.

### 3. Dump nflasha10 (the writable /etc partition)

```
sudo ~/opt/fx2venv/bin/python3 recovery_pico/dump_partition.py nflasha10
```

Produces `nflasha10.bin` (12 MB, FAT12, 24576 sectors, mkdosfs origin). Top level contains `hosts`, `passwd`, `services`,
`ld.so.preload` (24 bytes: `/etc/fx2boot/fx2hook.so`), `fx2boot/` (hook library and scripts), plus the existing Sony config files.

### 4. Patch the FAT12 metadata

Delete the ld.so.preload entry with `mtools` (Homebrew: `brew install mtools`):

```
cp nflasha10.bin nflasha10_patched.bin
mdel -i nflasha10_patched.bin ::/ld.so.preload
```

Exactly 4 bytes should differ between `nflasha10.bin` and `nflasha10_patched.bin`. All four are FAT12-standard deletion markers
(cluster chain terminator free + LFN entry marker + SFN first-byte to `0xE5`).

`fsck_msdos` passes identical warnings on both files, so the filesystem stays well-formed.

### 5. Build a minimal sparse image, flash it

The payload's `flash` command needs **Android Sparse format** — writing raw bytes puts them at sector 0 of the partition, which
would overwrite the FAT boot sector. `make_sparse.py` builds a 1112-byte sparse image that writes only the two sectors
containing the 4 patched bytes; the rest is `SPARSE_CHUNK_DONT_CARE`:

```
sudo ~/opt/fx2venv/bin/python3 recovery_pico/make_sparse.py \
    nflasha10.bin nflasha10_patched.bin nflasha10_patch.sparse
sudo ~/opt/fx2venv/bin/python3 recovery_pico/flash_nflasha10.py \
    nflasha10_patch.sparse
```

The payload prints `INFO wrote 2 sectors` on success.

### 6. Verify before power-cycle

```
sudo ~/opt/fx2venv/bin/python3 recovery_pico/dump_partition.py \
    nflasha10 --sectors 8 --out nflasha10_verify.bin
cmp -l nflasha10_verify.bin <(dd if=nflasha10_patched.bin bs=512 count=8)
```

Expect zero diffs.

### 7. Power cycle

Battery out **30 seconds**, back in. SD card slots empty. Power on.

The hook is still on flash but `/etc/ld.so.preload` no longer names it, so the dynamic loader has nothing to preload. The camera
boots clean.

### 8. Clean up with the kit's own uninstall

From a stock-booted camera, run the kit's `loader_uninstall` (W41) to also remove the `/etc/fx2boot/` folder:

```
sudo path/to/fx2venv/bin/python3 \
    windows/tools/camera_tests/CT6_memory_read_check/fx2_batch.py \
    loader_uninstall --go --firmware-shown 1.01 --writes-flash
```

W41's report should confirm `/etc/ld.so.preload` was already absent (we removed it) and the fx2boot/ folder is now gone too.

## What the scripts do

In `recovery_pico/`:

| File | Purpose |
|------|---------|
| `fb.py` | Minimal libusb fastboot client. Supports `oem`, `getvar`, `download`, `flash`, `upload`. Needs sudo. |
| `dump_partition.py` | Wraps `oem partition dump <name> <off_sec> <sz_sec>` + `upload` to pull a whole partition or a sector range. |
| `make_sparse.py` | Diffs two raw images and emits an Android Sparse image that writes only the differing sectors (DON'T_CARE for the rest). |
| `flash_nflasha10.py` | Sends `download:<size>`, streams a sparse image, sends `flash:nflasha10`. |
| `xts_decrypt.py` | Re-decrypts a raw partition dump locally with the ILCE-7M4-RE keys. Not needed if the payload has already decrypted on the camera side. |

Keys are not shipped in this repo. Get them from ILCE-7M4-RE's `keys.py`.

## Gotchas

- Camera must be OFF before pushing the payload — any other state prints `Error: b'carrier off'`.
- Hub-chained USB breaks fastboot enumeration. Camera must be direct-connected to the Mac.
- `fastboot get_staged` is a CLI wrapper; the raw protocol command is `upload` (that's what `fb.py` uses).
- `nflasha16` is encrypted even after the payload's XTS pass — different key or format, not needed for the unbrick.
- macOS "Allow Accessories" can block the Pico's drag-and-drop mount (use `picotool`) and can block a cold USB enumeration (click
  Allow in Settings → Privacy if the camera's fastboot device doesn't appear).

## Scope

The scripts in this repo are purposefully narrow: dump, diff, flash a minimal patch. The payload itself and the serial-boot
route are in ILCE-7M4-RE. Nothing here does anything that camera/ILCE-7M4-RE combined can't already do.
