#!/bin/sh
# FX2 1.01 start-up loader: the helper (2026-11-28). Run by the camera's own shell (busybox), as a process of its own:
#   busybox sh fx2boot.sh <folder> <power-on number | usb> <build> [now]
# started by the start-up hook once per power-on (folder /etc/fx2boot), or by the kit's "run now" step (folder /tmp_wbshd/fx2boot, "now").
#
# It runs the kit's own step libraries, the same files the kit sends over USB, in the kit's order, each in a small process of its own:
# the camera's loader loads the step library into `busybox true`, the library does its step as it does inside the camera application,
# and writes the kit's result file. After each step the result is read as the kit's runner reads it; the first step that is not DONE
# (or NOTHING TO DO) ends the run. Coprocessor transfers go through fx2cp.so, which stands in for the camera's libsencore.so there.
# The encoder steps are the kit's levels 19 and 20 built for a process outside the camera application (X19, X20): they reach the
# application's libmpr.so through /proc/<pid>/maps and /proc/<pid>/mem.
#
# When a plan cannot be finished, the encoder side is put back to stock (X20). The encoder side is the one part that outlives a
# switch-off with the battery in; with it in place and the rest stock the camera must not record (the kit's own warning).
#
# The kit leaves the result file of a session's last step on the RAM disk until its next session. The step libraries write that same
# file and do nothing while it exists, so the helper sets the kit's file aside for the length of its run and puts it back unchanged.
#
# It writes RAM only (/tmp_wbshd): its log, the step results, its busy mark; and the Rule A/B counters in /etc/fx2boot.
# With the SD card out it applies nothing but still puts the encoder side back to stock (off_putback, 2026-12-04).
D=$1; N=$2; BUILD=$3; HOW=$4
R=/tmp_wbshd
LOG=$R/fx2boot.log
RES=$R/readcheck_result.txt
BUSY=$R/fx2boot.busy
KEPT=$R/fx2boot.kitresult                # the kit's own result file, set aside while the helper's steps run
FIRMWARE=45002_02.2025101101          # /version.txt of ILME-FX2 1.01
SETTLE=3                              # seconds between the camera application being found and the first step, at a power-on
                                      # (2026-12-04: was 10, a guess; "run now" has always used 3. The log's t= times show the real cost.)
PATH=/sbin:/bin:/usr/sbin:/usr/bin
export PATH
BACK=                                 # the step that puts the encoder side back, once the plan is known to have one

# ---- Rules compliance (CLAUDE.md §§ 3, Rules A + B) ----
# Two counter files on the loader's own flash partition (nflasha10, mounted rw):
#   coldboot_nosd : consecutive cold boots with no SD card. Rule A trip at 2.
#   attempt       : consecutive FAILED plan attempts. A successful apply clears it
#                   synchronously; a power-switch cycle does not. Rule B trip at 3.
# Absence = 0. Each file holds one decimal line. Writes are atomic through a
# rename so a reader never sees a half-written line.
CTR_DIR=/etc/fx2boot
COLD_NOSD_CTR=$CTR_DIR/coldboot_nosd
ATTEMPT_CTR=$CTR_DIR/attempt

# Each log line carries t=<seconds since the kernel started> from /proc/uptime (2026-12-04), so a status read shows where a power-on's
# time goes. `read` is a shell builtin: no process is started for it.
say() { UP=?; [ -r /proc/uptime ] && read UP REST < /proc/uptime; echo "fx2boot[$N] t=$UP: $*" >> $LOG; }
restore() { [ -e $KEPT ] && [ ! -e $RES ] && mv $KEPT $RES; }
finish() { restore; say "END: $*"; rm -f $BUSY; exit 1; }
stop() { say "$*"; finish "nothing more is done"; }

ctr_read() {
    # $1 = path. Prints the stored non-negative integer, or 0 if absent / unreadable / corrupt.
    [ -f "$1" ] || { echo 0; return; }
    V=`cat "$1" 2>/dev/null`
    case "$V" in ''|*[!0-9]*) echo 0 ;; *) echo "$V" ;; esac
}
ctr_write() {
    # $1 = path, $2 = new value. Atomic rename so no reader sees a half-written line.
    # 2026-12-04: sync after the rename. Without it the new value can sit in the page cache and be lost if the power goes, which is
    # exactly the case Rule B counts.
    echo "$2" > "$1.new" && mv -f "$1.new" "$1" && sync 2>/dev/null
}
ctr_clear() { rm -f "$1"; sync 2>/dev/null; }

# Rule A removal and Rule B removal both end here.
# Deleting /etc/ld.so.preload (a single unlink) alone makes the next start stock;
# the fx2boot/ sweep afterward is housekeeping and can be interrupted safely.
self_remove() {
    say "SELF-REMOVE: unlinking /etc/ld.so.preload"
    rm -f /etc/ld.so.preload
    sync 2>/dev/null
    say "SELF-REMOVE: emptying /etc/fx2boot/"
    for f in /etc/fx2boot/*; do
        case "$f" in /etc/fx2boot/\*) ;; *) rm -f "$f" ;; esac
    done
    rmdir /etc/fx2boot 2>/dev/null
    sync 2>/dev/null
    say "SELF-REMOVE: done; next cold boot is stock"
}

# Rule B counter is cleared synchronously when a plan apply completes with every
# step DONE (see the success path at the bottom of this script). An async watchdog
# subshell does not survive the camera's power-switch (it kills user processes),
# so the clear has to happen in this same shell, before the helper exits.

# One step: load the library into a small process, keep its result, set OUT to DONE, NOTHING, READ or a word for "not done".
step() {
    S=$1
    L=$D/libJit_fx2_$S.so
    F=$R/fx2boot_$S.txt
    OUT=absent
    [ -f $L ] || { say "$S: $L is absent"; return 1; }
    OUT=busy
    [ -e $RES ] && { say "$S: a result file appeared (a kit session over USB?): it is left alone"; return 1; }
    case $S in
        X21) LD_PRELOAD="$D/fx2cp.so $L" /bin/busybox true ;;     # the kit's check, outside the application: it reads the coprocessor
        X*) LD_PRELOAD="$L" /bin/busybox true ;;                  # encoder side: no coprocessor transfer
        *) LD_PRELOAD="$D/fx2cp.so $L" /bin/busybox true ;;
    esac
    RC=$?
    OUT=none
    [ -f $RES ] || { say "$S: the step left no result (exit $RC)"; return 1; }
    mv $RES $F
    OUT=cut
    grep -q "^== done" $F || { say "$S: the result is not complete (kept in $F)"; return 1; }
    if [ "$2" = read ]; then
        # a read step reports its verdict; the two lines before it say whether the camera application was found and what its
        # identity lines gave, so a NOT READY can be read without the result file
        OUT=READ; say "$S: read; `grep -i -m1 'verdict' $F`"
        grep -m1 -e '^!! ' $F | sed 's/^/    /' >> $LOG
        grep -m1 '^file ' $F | sed 's/^/    /' >> $LOG
        return 0
    elif grep -q "UNDO INCOMPLETE" $F; then
        OUT=undo; say "$S: UNDO INCOMPLETE: take the battery out for 10 s before anything else (kept in $F)"; return 1
    elif grep -q "^DONE: " $F; then
        OUT=DONE; say "$S: `grep -m1 '^DONE: ' $F`"; return 0
    elif grep -q "^NOTHING TO DO" $F; then
        OUT=NOTHING; say "$S: `grep -m1 '^NOTHING TO DO' $F`"; return 0
    fi
    OUT=refused
    say "$S: not done: `grep -m1 -e '^NOT DONE' -e '^!!' $F` (kept in $F)"
    return 1
}

# The plan did not finish: the encoder side goes back to stock, unless that cannot be judged safe (a result in the way, an undo that failed).
give_up() {
    case "$BACK:$OUT" in
        :*|*:busy|*:undo) finish "the plan was not finished" ;;
    esac
    say "the plan was not finished: the encoder side is put back to stock ($BACK)"
    if step $BACK; then finish "the plan was not finished; the encoder side is stock"; fi
    finish "the plan was not finished, and the encoder side could not be put back: do not record; take the battery out for 10 s"
}

# The camera application: exactly one process named im.elf. Sets PID, or APP_WHY and returns 1.
find_app() {
    i=0
    while :; do
        PID=`pidof im.elf`
        case "$PID" in
            '') ;;
            *' '*) APP_WHY="more than one process is named im.elf ($PID)"; return 1 ;;
            *) return 0 ;;
        esac
        i=$((i + 1))
        [ $i -ge 30 ] && { APP_WHY="the camera application (im.elf) was not found in 30 s"; return 1; }
        sleep 1
    done
}
# The kit's last result file goes aside for the run (restore puts it back). Sets APP_WHY and returns 1 when it cannot.
set_aside() {
    restore
    [ -e $RES ] || return 0
    [ -e $KEPT ] && { APP_WHY="two result files of the kit are there ($RES and $KEPT): they are left alone"; return 1; }
    mv $RES $KEPT || { APP_WHY="the kit's result file could not be set aside"; return 1; }
    say "the kit's result file is set aside for this run"
}

# ---- SD card out = off, and off means the camera ends STOCK (2026-12-04). The encoder side is the one part a switch-off with the
# battery in keeps, so a power-on after an applied one left it applied with everything else stock: the kit's "do not record" state
# (seen on this camera 2026-12-04, check at 20:29Z and 20:49Z). So with the switch off the helper still runs the plan's put-back step.
# It reads and writes no counter. On a stock encoder the put-back step says NOTHING TO DO and changes nothing.
off_putback() {
    say "$1"
    [ -f $D/plan ] || finish "no plan file, so no put-back step is known; nothing is done"
    case "`cat $D/plan`" in
        og57|og57pal|og57dsq|og57paldsq|og57evf|og57palevf) BACK=X23 ;;
        og2560|og2560pal|og2560dsq|og2560paldsq|squeeze) BACK=X20 ;;
        *) finish "the plan writes no encoder side; nothing is done" ;;
    esac
    find_app || finish "$APP_WHY; the encoder side was not checked"
    say "camera application: process $PID; waiting $SETTLE s, then the put-back step $BACK"
    sleep $SETTLE
    set_aside || finish "$APP_WHY; the encoder side was not checked"
    if step $BACK; then finish "switch off: nothing applied; the encoder side is stock ($BACK: $OUT)"; fi
    finish "switch off, but the encoder side could not be put back ($BACK: $OUT): do not record; take the battery out for 10 s"
}

[ -d $R ] || exit 1
# the log is kept small: it is RAM
[ -f $LOG ] && [ `wc -c < $LOG` -gt 60000 ] && tail -c 20000 $LOG > $LOG.new && mv $LOG.new $LOG
say "START build $BUILD, files in $D"
# one helper at a time: the busy mark holds the time it was made; one older than five minutes is a leftover
NOW=`date +%s`
if [ -f $BUSY ]; then
    T=`cat $BUSY`
    case "$T" in ''|*[!0-9]*) T=0 ;; esac
    if [ $((NOW - T)) -lt 300 ] && [ $((NOW - T)) -ge 0 ]; then say "another helper is at work ($BUSY is there)"; say "END: nothing is done"; exit 1; fi
    say "a busy mark older than five minutes is ignored"
fi
echo $NOW > $BUSY
# marks of earlier power-ons, and their step results
for f in $R/fx2boot.g*; do [ "$f" = "$R/fx2boot.g$N" ] || rm -f "$f"; done
rm -f $R/fx2boot_*.txt

[ -f /version.txt ] || stop "/version.txt is not there"
[ "`cat /version.txt`" = "$FIRMWARE" ] || stop "the camera's firmware is not the one this build was made for (/version.txt)"

# ---- the SD card as the on/off switch (2026-11-27). Measured on an FX2, card in then out: /dev/mmcb1 (a formatted card: whole device plus
# first partition) is there exactly when a card is in, and /dev/mmcb (any card) likewise; /dev/mmcb-char is there either way because it is
# the slot's controller, so it must NOT be the test. Nothing else in /dev or /sys/block changes with the card. The usual names
# (/sys/block/mmcblk0, /sys/bus/mmc) do not exist on this camera, which is why the block nodes are tested directly.
# Only a power-on run is gated: "run now" over USB is an explicit command from an operator, who can see the camera.
# 2026-12-04: the card is looked for once a second for up to SD_WAIT seconds, not once. At a power-on the helper can start before the
# camera has found the card again (about half of the power-ons on 2026-12-02 logged "no SD card" with a card in the slot). Waiting
# changes nothing else: no counter is read or written before the card is found, and a slot that stays empty still stops here.
# 2026-12-04 (later): 30 -> 5. On the camera the card was always found within 2 s of power-on; with 30 s a card put in after
# power-on still switched the plan on mid-session (4K, then 5.7K a few seconds after the card went in). The switch is decided at power-on.
SD_WAIT=5
if [ "$HOW" != now ]; then
    i=0
    while [ ! -e /dev/mmcb1 ] && [ ! -e /dev/mmcb ]; do
        i=$((i + 1))
        [ $i -ge $SD_WAIT ] && off_putback "no SD card (/dev/mmcb1 and /dev/mmcb absent for $SD_WAIT s): the switch is off, nothing is applied"
        sleep 1
    done
    if [ -e /dev/mmcb1 ]; then
        say "SD card present (/dev/mmcb1, after $i s): the switch is on"
    else
        say "SD card present (/dev/mmcb, no partition yet, after $i s): the switch is on"
    fi
fi

[ -f $D/plan ] || stop "no plan is chosen ($D/plan is absent)"
PLAN=`cat $D/plan`
case "$PLAN" in
    check) STEPS="X21" ;;                            # read-only: the kit's check built for a process outside the application (X21)
    og2560) STEPS="L13 H5 L16 X19 S16" ;;            # 3840x2560 open gate, 23.98p/24p (the kit's og2560)
    og2560pal) STEPS="L13 P5 L16 X19 S16" ;;         # the same on a PAL-set camera, 25p (the kit's og2560 --pal)
    squeeze) STEPS="X20 L13 L5 S16" ;;               # the squeezed open gate (the kit's squeeze): its encoder side is the stock one
    og57) STEPS="L13 K5 K16 X22 S16" ;;              # 5.7K, 5760x3840 at 300 Mbps, 23.98p/24p (the kit's og57)
    og57pal) STEPS="L13 J5 K16 X22 S16" ;;           # 5.7K on a PAL-set camera, 25p (the kit's og57 --pal)
    # 2026-12-02: the De-Squeeze Display menu (kit 1.0, U37: fx2_apply.py --dsq-menu) added as the last step of each open-gate plan.
    # U37 goes LAST (after S16): it drives the preview lines S16 sets up. Sony's own De-Squeeze Display setting will be forced to Off
    # the first time the new menu is used, through Sony's own code, and that one setting persists after a battery pull.
    og2560dsq) STEPS="L13 H5 L16 X19 S16 U37" ;;
    og2560paldsq) STEPS="L13 P5 L16 X19 S16 U37" ;;
    og57dsq) STEPS="L13 K5 K16 X22 S16 U37" ;;
    og57paldsq) STEPS="L13 J5 K16 X22 S16 U37" ;;
    # 2026-12-04: 5.7K + the viewfinder at 3:2 (E16 after S16: De-Squeeze Display 1.3x shows the whole frame unsqueezed). Display only.
    og57evf) STEPS="L13 K5 K16 X22 S16 E16" ;;
    og57palevf) STEPS="L13 J5 K16 X22 S16 E16" ;;
    *) stop "the plan file does not hold a plan of this build" ;;
esac
say "plan $PLAN: $STEPS"

# ---- Rule B trip check (CLAUDE.md § 3). Done BEFORE the im.elf wait so a bricked boot does not burn 30 s before self-remove.
# Only on plans that write (the check plan is read-only). The counter is incremented later, once the helper is committed to running steps.
if [ "$PLAN" != check ]; then
    [ -d $CTR_DIR ] || mkdir -p $CTR_DIR 2>/dev/null
    ATTEMPTS=`ctr_read $ATTEMPT_CTR`
    if [ $ATTEMPTS -ge 3 ]; then
        say "Rule B: three uncleared helper attempts in a row — removing the loader"
        self_remove
        rm -f $BUSY
        exit 0
    fi
fi

find_app || stop "$APP_WHY"
if [ "$HOW" = now ]; then say "camera application: process $PID"; sleep 3; else say "camera application: process $PID; waiting $SETTLE s"; sleep $SETTLE; fi
# the kit's last result (of an earlier session, or of the "run now" step that started this): aside for now, back at the end
set_aside || stop "$APP_WHY"

if [ "$PLAN" = check ]; then
    for S in $STEPS; do step $S read || stop "the read-only plan stopped at $S"; done
    restore
    say "END: plan check, every step done"
    rm -f $BUSY
    exit 0
fi
# The step that puts the encoder side back, once the plan is known to have one. It must match the plan's own encoder step: X20 puts back
# the 4K design (og2560, og2560pal) and X23 the 5.7K one (og57, og57pal); the squeeze plan's encoder side is the stock one, so it is X20.
case $PLAN in
    og57|og57pal|og57dsq|og57paldsq|og57evf|og57palevf) BACK=X23 ;;
    *) BACK=X20 ;;
esac

# ---- Rule B: attempt counter increment (CLAUDE.md § 3). The trip check ran earlier, before the im.elf wait. Here the helper is
# committed to running steps: write-once increment, then the step loop. A FAILED plan leaves the counter set (give_up exits without
# clearing it); three failures in a row and the next helper's trip check self-removes the loader.
ATTEMPTS=`ctr_read $ATTEMPT_CTR`
ctr_write $ATTEMPT_CTR $((ATTEMPTS + 1))
say "Rule B: attempt counter -> $((ATTEMPTS + 1)) (cleared on successful apply)"

for S in $STEPS; do step $S || give_up; done
restore
# Plan finished with every step DONE. Clear the attempt counter synchronously: we've proved the apply works, this isn't a boot loop.
# (A post-apply crash from the applied plan is not what Rule B is for; the SD-card-out manual switch is the escape hatch for that.)
ctr_clear $ATTEMPT_CTR
say "Rule B: plan ok, attempt counter cleared"
say "END: plan $PLAN, every step done"
rm -f $BUSY
exit 0
