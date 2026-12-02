#!/usr/bin/env python3
"""Dump an eMMC partition by chunks via the fastboot payload.
Partition dump offsets and sizes are in SECTORS (512 bytes).
Usage: sudo python3 dump_partition.py <partname> <total_sectors_hex> <local_out>
Example: sudo python3 dump_partition.py nflasha15 0x123800 nflasha15.bin
"""
import sys, os
import usb.core, usb.util

VID, PID = 0x18D1, 0x4EE0
SECTOR = 512
CHUNK_SECTORS = 0x8000  # 16MB per chunk (known-good)

def connect():
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        print("device not on bus — re-push payload"); sys.exit(2)
    try: dev.set_configuration()
    except usb.core.USBError: pass
    intf = dev.get_active_configuration()[(0,0)]
    ep_out = usb.util.find_descriptor(intf, custom_match=lambda e:
        usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT)
    ep_in = usb.util.find_descriptor(intf, custom_match=lambda e:
        usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_IN)
    return dev, ep_out, ep_in

def send(ep_out, cmd):
    print(f"-> {cmd.decode(errors='replace')}")
    ep_out.write(cmd, timeout=5000)

def recv_until_status(ep_in):
    while True:
        try:
            resp = ep_in.read(512, timeout=30000).tobytes()
        except usb.core.USBError as e:
            print(f"read error: {e}"); return None, None
        tag, body = resp[:4], resp[4:]
        try: txt = body.decode()
        except UnicodeDecodeError: txt = body.hex()
        print(f"<- {tag.decode(errors='replace')} {txt}")
        if tag in (b"OKAY", b"FAIL", b"DATA"):
            return tag, body

def dump_chunk(ep_out, ep_in, partname, off_sec, sz_sec, out_file):
    cmd = f"oem partition dump {partname} 0x{off_sec:x} 0x{sz_sec:x}".encode()
    send(ep_out, cmd)
    tag, _ = recv_until_status(ep_in)
    if tag != b"OKAY":
        return False, 0
    send(ep_out, b"upload")
    tag, body = recv_until_status(ep_in)
    if tag != b"DATA":
        return False, 0
    size = int(body.decode().strip(), 16)
    got = 0
    while got < size:
        want = min(0x1000, size - got)
        chunk = ep_in.read(want, timeout=60000).tobytes()
        if not chunk: break
        out_file.write(chunk); got += len(chunk)
    tag, _ = recv_until_status(ep_in)
    return tag == b"OKAY" and got == size, got

def main():
    if len(sys.argv) != 4:
        print(__doc__); sys.exit(1)
    partname = sys.argv[1]
    total_sectors = int(sys.argv[2], 0)
    out = sys.argv[3]
    print(f"dumping {partname}, {total_sectors} sectors = {total_sectors*SECTOR} bytes")

    dev, ep_out, ep_in = connect()
    with open(out, "wb") as f:
        off = 0
        while off < total_sectors:
            sz = min(CHUNK_SECTORS, total_sectors - off)
            print(f"=== chunk off=0x{off:x}+{sz:x} ({off*SECTOR}/{total_sectors*SECTOR} bytes done) ===")
            ok, got = dump_chunk(ep_out, ep_in, partname, off, sz, f)
            if not ok:
                print(f"chunk failed at off=0x{off:x}, aborting"); sys.exit(3)
            # Payload may clamp to partition size and give fewer sectors than requested.
            off += got // SECTOR
            if got % SECTOR:
                print(f"warn: {got} bytes not sector-aligned"); break
    print(f"done. {out} = {os.path.getsize(out)} bytes")

if __name__ == "__main__":
    main()
