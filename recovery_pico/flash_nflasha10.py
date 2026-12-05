#!/usr/bin/env python3
"""Flash a minimal sparse patch to nflasha10 via the ILCE-7M4-RE payload.

Usage: sudo python3 flash_nflasha10.py <patch.sparse>

Steps:
  1. download:<size>  — reserve buffer on camera
  2. stream sparse bytes
  3. flash:nflasha10  — camera applies sparse image (RAW chunks encrypted on write,
                        DONT_CARE sectors untouched)
Only the RAW chunks of the sparse image write to flash. Everything else is
untouched. See make_sparse.py for building a sparse image from a diff.
"""
import sys, os
import usb.core, usb.util

VID, PID = 0x18D1, 0x4EE0

def connect():
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        print("device not on bus — re-push payload first"); sys.exit(2)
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

def recv_status(ep_in):
    """Read packets until OKAY/FAIL/DATA. Prints INFO. Returns (tag, body)."""
    while True:
        resp = ep_in.read(512, timeout=30000).tobytes()
        tag, body = resp[:4], resp[4:]
        try: txt = body.decode()
        except UnicodeDecodeError: txt = body.hex()
        print(f"<- {tag.decode(errors='replace')} {txt}")
        if tag in (b"OKAY", b"FAIL", b"DATA"):
            return tag, body

def main():
    if len(sys.argv) != 2:
        print(__doc__); sys.exit(1)
    sparse_path = sys.argv[1]
    with open(sparse_path, "rb") as f:
        data = f.read()
    size = len(data)
    print(f"sparse image: {sparse_path}  ({size} bytes)")

    dev, ep_out, ep_in = connect()

    # 1. download:<8-hex-chars size>
    send(ep_out, f"download:{size:08x}".encode())
    tag, body = recv_status(ep_in)
    if tag != b"DATA":
        print("download handshake refused"); sys.exit(3)
    reserved = int(body.decode().strip(), 16)
    if reserved != size:
        print(f"camera reserved {reserved}, we have {size}")
        sys.exit(4)

    # 2. stream data
    print(f"streaming {size} bytes...")
    off = 0
    while off < size:
        chunk = data[off:off+0x1000]
        ep_out.write(chunk, timeout=10000)
        off += len(chunk)
    tag, _ = recv_status(ep_in)
    if tag != b"OKAY":
        print("download failed after stream"); sys.exit(5)

    # 3. flash
    send(ep_out, b"flash:nflasha10")
    tag, _ = recv_status(ep_in)
    if tag == b"OKAY":
        print("\nFLASH OK.")
    else:
        print("\nFLASH FAILED — camera state may need investigation.")
        sys.exit(6)

if __name__ == "__main__":
    main()
