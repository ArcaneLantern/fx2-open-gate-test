#!/usr/bin/env python3
"""AES-XTS decrypt a raw Sony eMMC partition dump. Local-side helper for
re-decrypting what the camera's fastboot payload already encrypted on its
way out, or for decoding a dump taken by other means.

Usage:
  python3 xts_decrypt.py <in.bin> <out.bin> [start_sector]

start_sector = 0 → tweak starts at 0 (partition-relative).
Pass partition's eMMC absolute start sector for physical-tweak mode.
Assumes 512-byte sectors.

Keys are NOT shipped in this repo. The FX2's user-area XTS key is the same as
the ILCE-7M4 (A7 IV), shared across the CXD90057 "Mira" AP generation. Get it
from https://github.com/DavidBuchanan314/ILCE-7M4-RE (keys.py) and put it in
either:

  FX2_XTS_KEY env var                (128 hex chars = 64 bytes; two concatenated
                                      AES-256 subkeys as XTS requires)
  ./fx2_xts.key                       (same format, no whitespace/newlines)

Running this script without a key set exits with a pointer to the repo above.
"""
import os, sys
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

SECTOR = 512
KEY_PATH = "fx2_xts.key"


def load_key() -> bytes:
    hex_key = os.environ.get("FX2_XTS_KEY")
    if not hex_key and os.path.isfile(KEY_PATH):
        hex_key = open(KEY_PATH).read().strip()
    if not hex_key:
        print("No XTS key loaded. Set FX2_XTS_KEY or put the key in ./fx2_xts.key.")
        print("The key is in DavidBuchanan314/ILCE-7M4-RE (keys.py). See xts_decrypt.py's docstring.")
        sys.exit(2)
    if len(hex_key) != 128:
        print(f"Key must be 128 hex chars (64 bytes); got {len(hex_key)}.")
        sys.exit(2)
    return bytes.fromhex(hex_key)


def decrypt(key: bytes, in_path: str, out_path: str, start_sector: int) -> None:
    with open(in_path, "rb") as f:
        data = f.read()
    n_sectors = len(data) // SECTOR
    print(f"decrypting {n_sectors} sectors starting at tweak {start_sector}")
    out = bytearray()
    for i in range(n_sectors):
        tweak = (start_sector + i).to_bytes(16, "little")
        dec = Cipher(algorithms.AES(key), modes.XTS(tweak)).decryptor()
        chunk = data[i*SECTOR:(i+1)*SECTOR]
        out += dec.update(chunk) + dec.finalize()
    tail = data[n_sectors*SECTOR:]
    if tail:
        print(f"  tail of {len(tail)} bytes (unaligned) appended raw")
        out += tail
    with open(out_path, "wb") as f:
        f.write(out)
    print(f"wrote {len(out)} bytes -> {out_path}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    start = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
    decrypt(load_key(), sys.argv[1], sys.argv[2], start)
