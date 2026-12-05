#!/usr/bin/env python3
"""Build a minimal Android Sparse image that writes only the sectors differing
between two raw partition images. Sectors that match stay DONT_CARE.

Usage:
  python3 make_sparse.py <original.bin> <patched.bin> <out.sparse>

Both inputs must be the same size and a multiple of the sector size (512).
The sparse image's TOTAL_BLKS matches the input size in sectors; the camera's
fastboot payload writes only the RAW chunks, leaving DONT_CARE sectors
untouched.
"""
import struct, sys

BLK_SZ = 512
SPARSE_MAGIC = 0xED26FF3A
RAW = 0xCAC1
DONT_CARE = 0xCAC3


def diff_sectors(a: bytes, b: bytes) -> list[int]:
    assert len(a) == len(b), f"size mismatch: {len(a)} vs {len(b)}"
    assert len(a) % BLK_SZ == 0, f"inputs must be sector-aligned (got {len(a)} bytes)"
    return [i for i in range(len(a) // BLK_SZ) if a[i*BLK_SZ:(i+1)*BLK_SZ] != b[i*BLK_SZ:(i+1)*BLK_SZ]]


def build_chunks(patched: bytes, diffs: list[int], total_blks: int) -> list[tuple[int, int, bytes]]:
    """Walk sector-by-sector; group consecutive same-kind sectors into chunks."""
    chunks = []
    i = 0
    while i < total_blks:
        if i in diffs:
            # consecutive RAW run
            j = i
            while j < total_blks and j in diffs:
                j += 1
            chunks.append((RAW, j - i, patched[i*BLK_SZ:j*BLK_SZ]))
            i = j
        else:
            j = i
            while j < total_blks and j not in diffs:
                j += 1
            chunks.append((DONT_CARE, j - i, b""))
            i = j
    return chunks


def main():
    if len(sys.argv) != 4:
        print(__doc__); sys.exit(1)
    src, dst, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(src, "rb") as f:
        original = f.read()
    with open(dst, "rb") as f:
        patched = f.read()
    diffs = set(diff_sectors(original, patched))
    total_blks = len(patched) // BLK_SZ
    if not diffs:
        print("inputs are identical — nothing to flash"); sys.exit(2)
    chunks = build_chunks(patched, diffs, total_blks)
    header = struct.pack(
        "<IHHHHIIII",
        SPARSE_MAGIC,
        1, 0,
        28,          # file_hdr_sz
        12,          # chunk_hdr_sz
        BLK_SZ,
        total_blks,
        len(chunks),
        0,           # image_checksum (ignored by camera)
    )
    out = bytearray(header)
    for ctype, nblk, data in chunks:
        out += struct.pack("<HHII", ctype, 0, nblk, 12 + len(data))
        out += data
    assert sum(n for _, n, _ in chunks) == total_blks, "block-count accounting broken"
    with open(out_path, "wb") as f:
        f.write(out)
    print(f"sparse image: {out_path}")
    print(f"  size on disk: {len(out)} bytes")
    print(f"  chunks: {len(chunks)}  total blocks: {total_blks}")
    print(f"  modified sectors: {sorted(diffs)}")


if __name__ == "__main__":
    main()
