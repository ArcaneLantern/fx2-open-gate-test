#!/usr/bin/env python3
"""Minimal fastboot client over libusb.
Usage:
  sudo python3 fb.py <command>                      # send + show response
  sudo python3 fb.py get_staged <local_file>        # pull staged data to file
Examples:
  sudo python3 fb.py oem help
  sudo python3 fb.py oem partition dump nflasha7    # stage
  sudo python3 fb.py get_staged /tmp/nflasha7.bin   # retrieve
"""
import sys
import usb.core, usb.util

VID, PID = 0x18D1, 0x4EE0

def connect():
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        print("device not on bus — re-push payload first"); sys.exit(2)
    try:
        dev.set_configuration()
    except usb.core.USBError:
        pass
    cfg = dev.get_active_configuration()
    intf = cfg[(0,0)]
    ep_out = usb.util.find_descriptor(intf, custom_match=lambda e:
        usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT)
    ep_in = usb.util.find_descriptor(intf, custom_match=lambda e:
        usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_IN)
    return dev, ep_out, ep_in

def send(ep_out, ep_in, cmd):
    if len(cmd) > 64:
        print(f"command too long ({len(cmd)} > 64)"); sys.exit(1)
    print(f"-> {cmd.decode(errors='replace')}")
    ep_out.write(cmd, timeout=5000)

def recv_status(ep_in):
    """Read status packets, handling INFO/OKAY/FAIL/DATA. Returns (tag, body)."""
    while True:
        try:
            resp = ep_in.read(512, timeout=30000).tobytes()
        except usb.core.USBError as e:
            print(f"read error: {e}"); return None, None
        tag = resp[:4]
        body = resp[4:]
        try:
            txt = body.decode()
        except UnicodeDecodeError:
            txt = body.hex()
        print(f"<- {tag.decode(errors='replace')} {txt}")
        if tag in (b"OKAY", b"FAIL", b"DATA"):
            return tag, body

def do_get_staged(local_file):
    dev, ep_out, ep_in = connect()
    send(ep_out, ep_in, b"upload")
    tag, body = recv_status(ep_in)
    if tag != b"DATA":
        print(f"expected DATA, got {tag}"); sys.exit(3)
    size = int(body.decode().strip(), 16)
    print(f"reading {size} bytes to {local_file}")
    got = 0
    with open(local_file, "wb") as f:
        while got < size:
            want = min(0x1000, size - got)  # 4KB chunks, matches USB bulk
            chunk = ep_in.read(want, timeout=60000).tobytes()
            if not chunk:
                print(f"  short read at {got}/{size} — aborting"); break
            n = f.write(chunk)
            if n != len(chunk):
                print(f"  write short: {n} vs {len(chunk)}"); break
            got += len(chunk)
            if got % (1024*1024) < 0x1000:
                print(f"  {got}/{size}")
        f.flush()
    import os
    actual = os.path.getsize(local_file)
    print(f"wrote {got} bytes (file size on disk: {actual})")
    tag, body = recv_status(ep_in)

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    if sys.argv[1] == "get_staged" and len(sys.argv) == 3:
        do_get_staged(sys.argv[2]); return
    dev, ep_out, ep_in = connect()
    cmd = " ".join(sys.argv[1:]).encode()
    send(ep_out, ep_in, cmd)
    recv_status(ep_in)

if __name__ == "__main__":
    main()
