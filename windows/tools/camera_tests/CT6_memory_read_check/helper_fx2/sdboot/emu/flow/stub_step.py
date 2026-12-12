#!/usr/bin/env python3
"""(2026-12-10 RED copy, FX2_Report/emu/red/flow_red: colour model with the RED look O16-O19 and refusals; 2026-12-08 keytrigger copy: adds the key watcher X31, scripted by state["x31"]; earlier: 2026-12-08 copy for the colour put-back, FX2_Report/emu/og69/putback/flow_c17; from flow_x28: adds the colour model R16/R17, C16/C17.) Stand-in for `LD_PRELOAD=<step library> /bin/busybox true` in test_fx2boot_flow.py: plays one step against the model in <t>/state.json
and writes the kit's result file the way the real step would. usage: stub_step.py <t> true"""
import json
import os
import re
import sys
from pathlib import Path

t = Path(sys.argv[1])
st = json.loads((t / "state.json").read_text())
lib = os.environ["LD_PRELOAD"].split()[-1]
step = re.search(r"libJit_fx2_(\w+)\.so$", lib).group(1)
st["ran"].append(step)
res = t / "tmp/readcheck_result.txt"
fail = {f.split(":")[0]: (f.split(":") + ["refused"])[1] for f in st["fail"]}
# 2026-12-08 (keytrigger): "<step>@<n>" fails only the n-th run of that step (n counts this run)
for f in list(fail):
    if "@" in f:
        nm, nth = f.split("@")
        how = fail.pop(f)
        if st["ran"].count(nm) == int(nth):
            fail[nm] = how
head = "readcheck 1 level %s\n" % re.sub(r"^\D+", "", step)
DESIGN = {"X22": ("apply", "57"), "X23": ("back", "57"), "X24": ("apply", "69"), "X25": ("back", "69")}


def write(body):
    if res.exists():                      # the real libraries open the result file O_EXCL and do nothing when it is there
        return
    res.write_text(head + body + "== done, bytes written before this line: 1\n")


if step == "X29":                         # 2026-12-08: the power-on card check: its own report file, run in the background by card_check
    # The camera's /proc/<pid>/stat is modelled in <t>/proc: "R" while the check runs, "Z" once it has exited (a child not yet reaped).
    pd = t / "proc" / str(os.getpid()); pd.mkdir(parents=True, exist_ok=True)
    (pd / "stat").write_text("%d (busybox) R 1\n" % os.getpid())
    st["x29_busy"] = (t / "tmp/fx2boot.busy").exists()
    st["x29_kit_result"] = res.exists()
    (t / "state.json").write_text(json.dumps(st))     # the state first: the loader goes on as soon as the report is complete
    kind = st.get("x29", "found")
    rep = t / "tmp/fx2boot_X29.txt"
    body = ("fx2read fx2cardprobe_v1 X29 for ILME-FX2 1.01; read-only\n== nodes\nnode /dev/mmcb mode 006180 rdev 250:30 block\n"
            "fs exfat partoff 32768 vollen 250544128 fatoff 16384 fatlen 16384 heapoff 32768 clusters 978560 root 4\n")
    if kind == "hang":
        import time; time.sleep(40)
    elif kind == "found":
        rep.write_text(body + "found FX2BOOT/SETTINGS.TXT\ntext bytes 62 of 62\ntxt fx2boot settings test 2026-12-08\ntxt plan=og57lc4probe\n"
                       "txt gamut=awg4\ntxt\n== reads blocks 5 max_us 1907 total_us 17357\n== done\n")
    elif kind.startswith("keys:"):         # 2026-12-08 (cardsel): a found file whose checked key lines are given, "|" between lines
        rep.write_text(body + "found FX2BOOT/SETTINGS.TXT\ntext bytes 30 of 30\ntxt (the file's text)\n"
                       + "".join(l + "\n" for l in kind[5:].split("|") if l) + "== reads blocks 5 max_us 1907 total_us 17357\n== done\n")
    elif kind == "nofile":
        rep.write_text(body + "no FX2BOOT folder\n== reads blocks 4 max_us 900 total_us 9000\n== done\n")
    elif kind == "cut":
        rep.write_text(body)
    elif kind == "error":
        rep.write_text(body + "!! pread at 0x1000 returned -5: stopped\n== reads blocks 1 max_us 900 total_us 900\n== done\n")
    (pd / "stat").write_text("%d (busybox) Z 1\n" % os.getpid())
    sys.exit(0)

if step == "X31":                         # 2026-12-08 (og69/keytrigger): the key watcher: plays the next scripted outcome, writes its own report
    st.setdefault("busy_at_x31", []).append((t / "tmp/fx2boot.busy").exists())
    st.setdefault("kit_at_x31", []).append((t / "tmp/readcheck_result.txt").exists())
    arm = t / "tmp/fx2boot_X31.arm"
    st.setdefault("arms", []).append(arm.read_text().strip() if arm.exists() else None)
    todo = st.get("x31") or []
    what = todo.pop(0) if todo else "stop"
    st["x31"] = todo
    rep = t / "tmp/fx2boot_X31.txt"
    head31 = "fx2read fx2keywatch_v1 X31 for ILME-FX2 1.01\n== level 31: the key watcher\nkw: armed C1 C2; run 7\n"
    if what in ("c1", "c2", "c3"):
        rep.write_text(head31 + "kw 4100 %s held 2 s in STILL\nkw 6100 FIRE %s (held 2 s in STILL, sys 2)\nkw summary: watched 6100 ms\nFIRE %s\nDONE: x\n== done\n"
                       % (what.upper(), what, what))
    elif what == "stop":
        rep.write_text(head31 + "STOP: the camera application's memory could not be read (gone?)\nkw summary: watched 9000 ms\n== done\n")
    elif what == "newer":                 # a newer power-on's helper removed this run's mark
        (t / "tmp/fx2boot.g7").unlink()
        rep.write_text(head31 + "STOP: the run mark is gone: a newer power-on's helper has started\n== done\n")
    elif what == "cut":
        rep.write_text(head31)
    elif what == "fire_c3":               # a bare FIRE c3 report (2026-12-10: C3 is armed when the RED steps are installed)
        rep.write_text(head31 + "FIRE c3\n== done\n")
    elif what == "fire_c4":               # a report the shell must not take (no C4)
        rep.write_text(head31 + "FIRE c4\n== done\n")
    (t / "state.json").write_text(json.dumps(st))
    sys.exit(0)

# 2026-12-11 (stability): the gate's sensor side. Each "on" step adds itself to st["gate"], its put-back removes it (NOTHING TO DO when
# absent), so a test can see what a failed C1 leaves applied. A failure "cut" models a step that wrote its sites and then left a result
# without "== done" (the shell's OUT=cut).
GATE_ON = {"L13": "L13", "K5": "K5", "K16": "K16", "S16": "S16", "E16": "E16"}
GATE_OFF = {"L14": "L13", "K6": "K5", "K17": "K16", "S17": "S16", "E17": "E16"}
if fail.get(step) == "cut":
    if step in GATE_ON:
        st.setdefault("gate", [])
        if step not in st["gate"]: st["gate"].append(step)
    if not res.exists():
        res.write_text(head + "lm site 0x1: written\n")
elif step in fail:
    write({"refused": "!! holds neither the stock nor the new bytes; nothing is written\n",
           "undo": "!! UNDO INCOMPLETE. Cold boot the camera (battery out) before anything else.\n"}[fail[step]])
elif step == "X27":                       # 2026-12-08: the power-on message; records the text it was given
    st.setdefault("msg", []).append(os.environ.get("FX2MSG"))
    if not st.get("x27_noresult"):
        write("message: %s\nDONE: message shown 1500 ms (300 passes), rows 208..271 put back in both buffers 0x438996000 0x43a734000\n" % os.environ.get("FX2MSG"))
elif step == "X28":                       # 2026-12-08: the mode probe; records whether the busy mark was still there when it ran
    st["busy_at_x28"] = (t / "tmp/fx2boot.busy").exists()
    if not st.get("x28_noresult"):
        write("mode t 0 ms first: sys 2 exp 1 gen 0 sw 0 key 00010203 04050607 08090a0b -> STILL\n"
              "DONE: words read 292 times, 1 changes; badge kept 30003 ms, wipes 227/129 (2914 polls)\n")
elif step == "X30":                       # 2026-12-08 (og69/keyprobe): the button probe; records the busy mark and whether the kit's file was aside
    st["busy_at_x30"] = (t / "tmp/fx2boot.busy").exists()
    st["kit_at_x30"] = (t / "tmp/readcheck_result.txt").exists()
    if not st.get("x30_noresult"):
        write("kp phase 1 0 1 WAIT\nkp 10300 8420100 00000000 00000001\n"
              "DONE: window read 287 times, 3 changes logged; prompts shown 74005 ms (7186 polls)\n")
elif step == "X26":
    if st["x26_result"]:
        write("verdict: SELECT %s\nSELECT %s\n" % (st["sel"], st["sel"]))
elif step in DESIGN:
    kind, mine = DESIGN[step]
    enc = st["enc"]
    if kind == "apply":
        if enc == "stock":
            st["enc"] = mine; write("DONE: every site holds the target bytes (apply)\n")
        elif enc == mine:
            write("NOTHING TO DO: every site already holds the target bytes\n")
        else:
            write("!! site holds neither the stock nor the new bytes; nothing is written\n")
    else:
        if enc == mine:
            st["enc"] = "stock"; write("DONE: every site holds the target bytes (put back)\n")
        elif enc == "stock":
            write("NOTHING TO DO: every site already holds the target bytes\n")
        else:
            write("!! site holds neither the stock nor the new bytes; nothing is written\n")
elif step in ("R16", "R17", "C16", "C17", "O16", "O17", "O18", "O19"):
    # the colour model: lc4 = the S-Log3 records (stock / logc4 by R16-R17 / log3g10 by O16-O17), gam = table A (stock / awg4 by C16-C17 /
    # rwg by O18-O19). 2026-12-10 (FX2_Report/emu/red, as emu_red_steps.py / emu_red_gamut.py show): a step meeting the OTHER look's bytes
    # holds neither its stock nor its new bytes -> refused, nothing written.
    key, new = {"R16": ("lc4", "logc4"), "R17": ("lc4", "logc4"), "C16": ("gam", "awg4"), "C17": ("gam", "awg4"),
                "O16": ("lc4", "log3g10"), "O17": ("lc4", "log3g10"), "O18": ("gam", "rwg"), "O19": ("gam", "rwg")}[step]
    cur = st.setdefault(key, "stock")
    if cur not in ("stock", new):
        write("!! site holds neither the stock nor the new bytes; nothing is written\n")
    elif step in ("R16", "C16", "O16", "O18"):
        if cur == "stock":
            st[key] = new; write("DONE: every site holds the target bytes (apply)\n")
        else:
            write("NOTHING TO DO: every site already holds the target bytes\n")
    else:
        if cur == new:
            st[key] = "stock"; write("DONE: every site holds the target bytes (put back)\n")
        else:
            write("NOTHING TO DO: every site already holds the target bytes\n")
elif step in GATE_ON or step in GATE_OFF:
    g = st.setdefault("gate", [])
    if step in GATE_ON:
        if step in g: write("NOTHING TO DO: every site already holds the target bytes\n")
        else: g.append(step); write("DONE: every site holds the target bytes (apply)\n")
    else:
        if GATE_OFF[step] in g: g.remove(GATE_OFF[step]); write("DONE: every site holds the target bytes (put back)\n")
        else: write("NOTHING TO DO: every site already holds the target bytes\n")
elif step in ("X19", "X20"):
    write("NOTHING TO DO: every site already holds the target bytes\n" if step == "X20" else "DONE: every site holds the target bytes (apply)\n")
else:
    write("DONE: every site holds the target bytes (apply)\n")
(t / "state.json").write_text(json.dumps(st))
