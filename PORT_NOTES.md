# Port notes: A7 IV 6.02 open gate → FX2 1.01 (in the FX3 kit's shape)

Everything here was read from the FX2 1.01 firmware update (`BODYDATA.DAT`, SHA-256 `7c12d1e4…9c9a`). Every step of the kit was emulated: Unicorn ran the FX2's own code where it mattered, and the built helper libraries ran against a model FX2. **On FX2s the squeezed open gate (issue #1, NTSC) and the true 3840 × 2560 open gate (issue #5, NTSC and PAL) work.**

The reference designs are the A7 IV's default open-gate state. It works on an A7 IV (2026-11-18 onwards): a true 3840 × 2560 file of the whole 3:2 sensor area in XAVC HS 4K and XAVC S 4K at 24p. Since 2026-11-24 its MP4 headers say 3840 × 2560 (Resolve opens the file at 3:2), and the 3:2 rear screen shows the picture with the focus frames. The kit's shape (launchers, the read-only check first, the closing dump, the FX2's own De-Squeeze Display kept and set for the 3:2 picture) is the FX3 kit's, which records open gate on two FX3s.

## First camera result (2026-11-25, issue #1) and the second kit (2026-11-26)

**What ran.** One tester, macOS launchers, firmware 1.01, read helper `fx2read_v1`. Evidence: `a7iv_map/evidence/fx2/tester_2026-11-25/`.
- Checks: READY every time.
- Every write step DONE with every site read back: L13, L5 (stored record of 0x8c0 found at 0x24de78c through the pointer chain), L16, L19 (101 + 6) and S16.
- L13 found no live division ("no unit of the present division exists"), also in a first run that had started on MOVIE.
- That first run's L19 stopped at the service login ("Invalid response: -65528") before anything was sent.

**What failed.** Switching to MOVIE gave a purple flash, then the coprocessor stopped itself and the camera restarted to stock. This happened four times, once without S16.

The kept kprint record is identical each time:
- task CAM_VD_SEQUENCE, data abort at pc 0x507dae, lr 0x507da1, DFAR 0;
- r1 0x190cfc4, r5 0x190cfc0;
- the stack holds 0x50806b, 0x527fab, 0x55f343 and the settings block 0x196aa58.

**Read statically from the FX2 1.01 image:**
- **The abort is deliberate.** 0x507d28 (called from 0x508048) asks 0xba2500(8, 5, 4), "still busy at sync 4", and counts frames in 0x190cfc0. At 11 it prints "FW: S-Ele Refresh ng force exception" (0x507e4c), clears the counters and stores to address 0.
  - This is the A7 IV's F662/F667 signature and the ZV-E1 first test's (whose crash record has the same register shape).
  - On the A7 IV the cause was the raw write buffer (fixed by `dmmwb4688_v1`, F679/F680), and on the ZV-E1 the same.
  - FX2's kprint keeps no lines before the abort (the A7 IV's kept the IsAnyValidForSync lines), and its boot log restarts at boot, so nothing tells which stage was busy.
- **The record was right.** The camera's stored record of 0x8c0 differs from the emulated one only in flag bytes (+0xe7, +0xef, +0x102, +0x11a, +0x153, +0x15b, +0x16e, …), none of them a design byte.
- **The write buffer's id.** It is chosen at run time by 0xbc557c, the A7 IV's 0xa1fefa line for line, into +0x3c0:
  - 0x43e (key 0x57f, enlarged by L13) by default;
  - 0x63d (key 0x704, 73.4 MB) under one condition;
  - **0x608 (key 0x6a3, 27,864,320 bytes = the stock 3,958 rows, not enlarged)** when setting byte 0x18f62d8+0x7d is 1.

  That byte reads 0 in every dump, because the camera core's settings block is zero during a USB session. Which id the FX2 uses in its 4K mode is not known.
- **The snapshot image.** `/cp/tomco.txt` saves a "snapshot debug image" on an exception: `snapshotdbg_addr=0x09A21E00`, 48 MB, tag `SOLID_SSHOT` in the code. It survives a restart without power loss (issue #5 part 4: after the 60p restart the dump found `SOLID_SSHOT` with 11,263 non-zero bytes).

**The second kit: a diagnostic ladder** (`fx2_apply.py test1 | test2`; the full apply is unchanged).
- **Test 1 = L13 + B5.**
  - B5 is `fhband_fx2_v1`, the A7 IV's `fhband_v1` (F658), ported with `build_og_fx2.py`. Its 11 sensor cells are L5's own, so the sensor goes into the same full-height mode.
  - Its two picture records keep the stock 16:9 band, so the stage keeps its stock height. The stored record changes in 29 bytes (not +6/+7).
  - If it runs, the FX2 takes the full-height read-out, and the dump on MOVIE shows which write buffer was opened.
- **Test 2 = L13 + L5 only:** the A7 IV's two-step squeezed baseline (F682).
- **Read helper `fx2read_v2`:**
  - a site may hold a test design's bytes, reported TEST: test 1 shows the two records and the stored record as TEST and the 11 cells as TARGET;
  - the dump also reads the memory manager's workspace (54 pages from 0x21a5000; the pointer 0x192fc28 holds 0x21a5d18 in all three of the tester's dumps). The decoder lists live and left-over unit objects with their sizes, and the write-buffer keys 0x57f / 0x6a3 / 0x704;
  - last, it reads the first 4 pages of the snapshot area 0x9a21000 (CP_HI raised to 0x9b00000).
- **New pins:** check 9dd469a2, dump 1f51dc2a, B5 23e19cbe, B6 ea9c8628. Every other library rebuilt to its old pin.
- **Checks:** emu_fx2 23 cases, emu_fx2_write 57.

## Test 2 works (2026-11-26) and the third kit

**What ran** (issue #1, second comment; evidence `a7iv_map/evidence/fx2/tester_2026-11-26/`; kit fx2read_v2, macOS). Test 2 = L13 + L5, run twice: once with APS-C on by mistake, then from a cold boot with APS-C off.
- Both DONE. On MOVIE: a steady picture, no purple flash, no restart.
- Clips: HEVC 3840 × 2160 4:2:2 10-bit, 23.98p (the squeezed picture; plays on a Mac).
- **The dump on MOVIE** (`041723`): VERDICT READY.
  - S0–S10 TARGET; the sensor shadow is column 5 (127/129 rows; register row 0 holds 2), the full-height read-out.
  - The 0x8c0 stored record: 31/31 bytes as the design; L13's words 4/4 applied.
  - Sizes in the resize pages: 7008 × 4672 (the whole window) and 4336 × 2438.
  - The memory manager's workspace (at 0x21a5d18 as predicted): the raw write buffer was carved from key 0x57f (id 0x43e) at **33,003,520 bytes**, so L13 takes effect, and nothing of key 0x6a3 (id 0x608): **the id-0x608 lead is ruled out**.
  - Output buffers: 25 left-over objects of key 0x3f1 (id 0x2d9) at 13,271,040 bytes.
  - The snapshot area holds uninitialised RAM (no crash happened).
- **USB quirk:** two dump attempts met HID 054C:096F after the switch; a replug from live view fixed it.

**Conclusion.** The full-height read-out, the 4,688-row stage, the enlarged raw write buffer and the 27/32 squeeze all work on the FX2. The first kit's crash therefore comes from **L16 (output size) or L19 (encoder)**. The tester notes the FX6 kit's bisection also breaks at its L16.

**Read statically since** (FX2 1.01): the output-buffer chooser 0x51cb38 / loop 0x51cc58 (= A7 IV 0xa1fae0) takes the picture bytes from 0x51ee00 (= A7 IV 0x444814: w × h × 1 / 1.25 / 1.5 / 2 for format codes 1–4) for output records 1–3, stride 0x80 in the context.
- **Type 1:** id 0x4c3 below 3,317,761 bytes, else 0x4c4 (13,271,040).
- **Type 2, FX2 only:** id 0x69c below it (no row in the coprocessor's DmmCfg), else 0x2d9 (13,271,040) with the log line "FW: error! rc_out[%d] image data size excerrd mem size".
- **Otherwise** (records holding 0x295 / 0x43f / 0x2d9): 13,271,041 bytes or more gives 0x43f (no row on the FX2, as on the A7 IV; the FX3 and FX6 have one, 53 MB), more than 3,317,760 gives 0x2d9, else 0x295.
- **At 3840 × 2560** a record of format code 2 needs 12,288,000 bytes and fits; one of code 3 needs 14,745,600 bytes, which goes to 0x43f or overflows 0x2d9 / 0x4c4.
- **Where the records live.** The records are copied from a template, the saved copy of the output records: A7 IV 0x11cf838 (whose format code 2 its level 15 read on the camera, F686), FX2 0x15cd7e0 by build/port_addr.py (6 of 6 references). **That address was wrong** (corrected 2026-11-26, fourth kit): the getter 0xbc75de returns **0x15cdef8**. The third kit's decoder therefore showed zeros; the pages it saved hold the records. Per record: stride 0x2c from +4; w, h at +4/+6; format code at +0x20; type at +0x28.

**The third kit** (`fx2read_v3`: check 696c9be6, dump 6a234dde; no write library changed; APK 0.3):
- **The dump** also reads pages 0x15cd000–0x15ce000, and the decoder prints each output record's size, format code, type and picture bytes, and its bytes at 3840 × 2560.
- **Test 3** = L13 + L5 + L16; **test 4** = L13 + L5 + L16 + L19, each followed by the dump on MOVIE.
- **Order asked of the tester:** test 2 again (the output records in a state that does not crash), then tests 3 and 4.
- **Checks:** emu_fx2 23 cases (its model now holds output records), every selftest and dry run.

## Test 3 crashes, why, and the fourth kit (2026-11-26)

**On the camera** (issue #1, third comment; fx2read_v3, macOS, a cold boot before each run):

| Steps | On MOVIE |
|---|---|
| L13 + L5 (test 2) | runs, records |
| L13 + L5 + L16 (test 3) | restart, forced exception pc 0x507dae |
| L13 + L5 + L16 + L19 or N19, 4:2:2 and 4:2:0 | restart |
| L13 + L5 + S16 | runs, the 3:2 rear screen filled, records (pull request 3: `open_gate_squeezed`) |

So L16 is the first failing step. On the A7 IV the same word never crashed (F688: the camera stayed up and a recording stopped after a second).

**Read from the tester's v3 dump pages** (the records at their real address 0x15cdef8, in the working state and after the restart):

- The four output records are 3840 × 2160, 1920 × 1080, 1920 × 1080, 3840 × 2160, each with **format code 2 and type 0**: the A7 IV's values.
- So a 3840 × 2560 picture is 12,288,000 bytes and gets id 0x2d9 (13,271,040). **The output buffer is not the cause**; the type-2 case does not apply.
- The saved resize view at 0x15cd520 (what 0x51fbc0 filled last) has byte +5 = 1.

**The cause: an FX2-only step of the resize set-up** (0x51fbc0, `SyncRCCalc.cpp`; the A7 IV's is 0x4455a4).

- Both read the first scaler's picture size from the mode's two records (FX2 0x7ccd72 → 0x7cccc2: right +0x190 + right +0x1a4 − left +0x1a0, right +0x1a6) into view +0x3c/+0x3e, and the output size from the movie size table into +0x40/+0x42.
- The FX2 then, when view byte +5 is set (0x51fef8: `ldrb r0, [r4, #5]`; `cbz r0, 0x51ff22`), calls **0xbd3a32**. It stores `max(record size, output size × 0x10000 / (0x10000 − margin))` back to +0x3c/+0x3e, limited to the crop at +0x38/+0x3a. The margin comes from 0xbd6f34 (u16 words at 0x190f46e..0x190f47c, 0 unless its mode arguments say otherwise; switch 0x190fcd0).
- Byte +5 is set at 0x51ff52..0x51ff64 when request word +0x1c is not 0, +0x20 is 0, +0x88 is not 1 and +0x6c is 0.
- The chooser 0x51cb38 and 0x51ce14 copy view +0x3c/+0x3e to the context (+0x54c/+0x54e) as the second scaler's input size.
- **Stock:** max(4336 × 2438, 3840 × 2160) = 4336 × 2438. **With L16:** max(4336 × 2438, 3840 × 2560) = **4336 × 2560**, while L5's records make the first scaler deliver 4336 × 2438.
- Our reading of what follows: the second scaler is handed 2,560 rows that never arrive, its stage is still busy after 11 frames, and the firmware forces the exception. The size mismatch is shown; what the hardware does with it is inferred.
- A scan of every extracted image for this function's arithmetic finds it only in the **FX2 (0xbd3a62) and the A1 II (0xbceefc)**. The A7 IV, A7C II, A7S III, FX3, FX30, FX6 and ZV-E1 do not have it.

**Emulated** (`tools/modding/fx2/emu_rcinput_fx2.py`: 0x51fbc0 run alone on the FX2's image; 10 checks):

| State | First scaler in the view | By the records | Output |
|---|---|---|---|
| stock | 4336 × 2438 | 4336 × 2438 | 3840 × 2160 |
| L5 (`ogsq_fx2_v1`) | 4336 × 2438 | 4336 × 2438 | 3840 × 2160 |
| L5 + L16 (the crash state) | **4336 × 2560** | **4336 × 2438** | 3840 × 2560 |
| H5 (`ogh2560_fx2_v1`) + L16 | 4336 × 2560 | 4336 × 2560 | 3840 × 2560 |
| L5 + L16 + F16 (`fehold_fx2_v1`) | 4336 × 2438 | 4336 × 2438 | 3840 × 2560 |

The emulated view equals the view the camera saved, bytes 1 to 0x53, in the stock state (dump 045730) and in the working L13 + L5 + S16 state (dump 051533).

**The fourth kit** (`fx2read_v4`; APK 0.4; nothing of it has run on an FX2):

- **H5 / H6 = `ogh2560_fx2_v1`**: the A7 IV's `ogh2560_v1` (F712, F713: it works on the A7 IV, first scaler 4336 × 2560, the second scaler taking every row), ported by `build_og_fx2.py` like `ogsq_fx2_v1`. It has L5's 11 sensor cells and stored record; only the two records differ (162 bytes). It takes L5's place.
- **F16 / F17 = `fehold_fx2_v1`**, the fallback: one code word, 0x51fef8 `607990b1` → `607912e0` (0x51fefa `cbz r0, 0x51ff22` → `b 0x51ff22`), with the 16 code bytes before and after as guards. The override is skipped, and the second scaler enlarges 2,438 rows to 2,560 as on the A7 IV. It goes with L5, not with H5.
- **Targets:** test5 = L13 + H5; test6 = L13 + H5 + L16; og2560 = L13 + H5 + L16 + L19 + S16 (`open_gate_3840x2560_test`); test7 = L13 + L5 + F16 + L16 + L19. Put back without a cold boot: `fx2_apply.py putback-2560` / `putback-hold`.
- **The dump** reads one more page (0x190f000: the margin words) and decodes the saved resize view, the first-scaler size the records in place give, whether the two agree, the output records at 0x15cdef8, and the state of the fallback's code word. A site holding `ogh2560_fx2_v1`'s bytes is reported TEST2 (compared by SHA-256, so that the library stays within one upload packet).
- **Checks:** emu_rcinput_fx2 10; emu_fx2 22 cases + 3 foreign; emu_fx2_write 72; every selftest and dry run, also from the published tree. Libraries L13 to S17 rebuilt to their earlier pins.

| Library | SHA-256 (fourth kit) |
|---|---|
| check | `97516ead` |
| dump | `f4cb345a` |
| H5 | `47be321c` |
| H6 | `e459d65c` |
| F16 | `73a87e6d` |
| F17 | `6cc77afd` |

**Open (then):** the margin with SteadyShot Active; whether the FX2 takes a first-scaler picture above 2,450 rows; the encoder step L19 on an FX2; PAL. All but PAL are answered in issue #5 (below).

## The 3840 × 2560 open gate works; PAL; the fifth kit (2026-11-27)

**On the cameras** (issue #5; evidence `a7iv_map/evidence/fx2/tester_2026-11-26_issue5_test6/`, `tester_2026-11-26_pal/`; the NTSC og2560 zip was not downloaded):

- **og2560 (L13 + H5 + L16 + L19 + S16) works on an FX2 set to NTSC.** XAVC HS 4K and XAVC S 4K, 4:2:2 10-bit 3840 × 2560 at 23.976p; a 10 min 16 s clip (7.38 GiB) decodes with no error; audio, timecode and the rtmd track are kept; MediaInfo and Resolve read 3:2; in-camera playback, HDMI (the 3:2 frame squeezed into 1080p), monitor remote control and PC Remote work; both base ISOs; rows outside the 16:9 band blend in. The frame of a clip and a full-sensor still have the same framing within about 2%, so the 2,560 rows are the whole sensor height. So the FX2 takes the 4336 × 2560 first-scaler picture, and L19 runs.
- **SteadyShot Active works.** The dump with Active on: view first scaler 4336 × 2877 = 2560 / (1 − 7208/65536), records 4336 × 2560, output 3840 × 2560. The margin word 7208 applied **with the switch word at 3**, so my reading that a non-zero switch makes 0xbd6f34 return 0 was wrong; the dump now judges a margin from the view (pull request 6, second version). Why this mismatch runs while L5 + L16's (4336 × 2560 asked, 2,438 delivered) crashed is not known; maybe the stabiliser's crop path takes the first scaler from the view.
- **Test 6 (L13 + H5 + L16) froze the camera on REC** on another FX2 (the encoder still at 2,160 rows). The kit now calls it a diagnostic step and says not to record in it.
- **The power switch keeps half of the patch:** after off/on, every coprocessor site was stock (L13, H5, L16, S16) and every main-processor site of L19 still applied (101 av-cam, 4 libmpr rows, 2 MP4 heights). The coprocessor restarts; the main processor keeps its memory.
- **PAL, read-only** (a camera set to PAL, fx2read_v4): 4K 25p runs mode **0x880** (index 9; the saved resize view says mode 0x880). Its stored record at 0x24de61c equals the FX2 calculator's record under the **50 Hz input table** except run-time flag bytes (13 bytes). Mode 0x8c0's record there is the 24.00p one: of `ogsq_fx2_v1`'s 31 design bytes 22 are stock, so L5 and H5 refuse on PAL. Every other stage (sensor column 5 after movie entry, 7040 × 3958 stage, 4336 × 2438 first scaler, output records, raw write buffer) is the NTSC one. Every NTSC dump reads mode 0x880's record 22/31 against the PAL design.

**The fifth kit** (`fx2read_v5`; APK 0.5; the PAL steps ran on a camera since, see the next section):

- **Q5 / Q6 = `ogsq880_fx2_v1`**: `ogsq_v3` moved to mode 0x880 (the A7 IV's `ogsq880_v1`, which works on a PAL A7 IV, F965), built by `build_og_fx2.py` with the 50 Hz table: 11 sensor cells of mode 0x880's rows (other addresses than L5's), the shared record pair 0xdf9958 / 0xdfa510 (the same bytes as L5's: 0x880 and 0x8c0 share the pair), and 31 bytes of the stored record at 0x24de61c.
- **P5 / P6 = `ogh2560880_fx2_v1`**: Q5's cells and stored record with H5's two records (`combine()` in `build_og_fx2.py`, which asserts that H5's stored record and cells are L5's and that the pair is the shared one). 13 sites, 6,024 bytes.
- **Emulated on real records:** the write emulation now models a camera with a real FX2's record pages. On the PAL camera's pages Q5 and P5 apply, run again as NOTHING TO DO, put back byte for byte, and undo a lost write; L5 and H5 refuse there. On an NTSC camera's pages Q5 and P5 refuse. Q5 on P5's state and P5 on Q5's state write nothing. emu_fx2_write: 95 checks.
- **fx2read_v5** reads mode 0x880's 11 cells and its stored record too (sites `pal_*`, in the check only: the dump has no room left under the 65,520-byte upload limit, and its record pages show the record anyway). The PC judges each stored record by the design's own bytes, because the camera's run-time bytes make the whole record read OTHER. The report says "camera set to: NTSC / PAL", which sensor step is in place (L5, H5, B5, Q5, P5 or none), the encoder side's state, and **warns of the power-switch state** (L19 applied, every coprocessor site stock). emu_fx2: 28 cases + 3 foreign, including a PAL camera stock, with Q5 and with P5; the state reader gives the right answer on every real result we hold.
- **fx2_apply.py** takes `--pal` / `--ntsc`; without them it takes the family the newest check reads, or asks. With PAL: L5 → Q5, L6 → Q6, H5 → P5, H6 → P6 (test1 has no PAL form). New launchers `open_gate_3840x2560_pal`, `open_gate_squeezed_pal`, `open_gate_putback_3840x2560`.
- The publisher keeps contributed files under `windows/tools` (pull request 4's `fx2_batch.py`) instead of deleting them.

| Library | SHA-256 (fifth kit) |
|---|---|
| check | `a5bfb547` |
| dump | `8ad8e1ff` |
| Q5 | `04c9fd0f` |
| Q6 | `7a8ae584` |
| P5 | `b3b6094d` |
| P6 | `5b892e4c` |

Every other library is rebuilt to its fourth-kit pin.

**Open (then):** PAL on a camera; why the SteadyShot margin runs. PAL is answered below.

## PAL works, and part 4 (2026-11-26, issue #5; the sixth publish, 2026-11-27)

Evidence: `a7iv_map/evidence/fx2/tester_2026-11-27_pal_fifth/` (23 sessions, fx2read_v5, macOS) and `tester_2026-11-27_ntsc_part3-4/` (NTSC, fx2read_v4).

**PAL** (the same FX2 set to PAL, fifth kit, each run from a battery pull, each check READY and "camera set to: PAL"):
- `og2560 --pal` (L13 + P5 + L16 + L19 + S16), twice: XAVC S 4K 4:2:2 **3840 × 2560 at 25.000 fps**, DAR 3:2 with no "original" size in MediaInfo, 133 Mb/s, every frame decodes. Dump `233102` on MOVIE: register column 5, mode 0x880's record 31/31 as the design, raw buffer 4 applied, output record 0 3840 × 2560 format code 2, view first stage 7040 × 4688 → first scaler 4336 × 2560 → output 3840 × 2560 in mode 0x880, agreeing with the records; screen words 18 applied; av-cam 101 target; no exception. So L19's 25p descriptors work.
- SteadyShot Active on PAL (dump `233413`): view first scaler 4336 × 2877, the 11% margin, as on NTSC; it runs.
- `squeeze --pal` (L13 + Q5 + S16): XAVC S 4K 3840 × 2160 at 25 fps, the squeezed file; dump `233942`: view 4336 × 2438 → 3840 × 2160 in mode 0x880, agreeing.
- The guards: a `--pal` dry run refused while the newest check read NTSC; after the power switch the check (`232552`) read 48 coprocessor sites stock with L19 applied and printed the warning; a battery pull cleared it.
- On a PAL FX2, XAVC HS 4K is 50p only: PAL means XAVC S 4K 25p.
- **The closing dump ran before the switch was on MOVIE** in both apply runs (`231939`, `232944`: view of mode 0x5020). On macOS the camera is a USB drive again within seconds of each session (the five steps ran 5 s apart), and the old wait took that re-enumeration for the unplug. The wait now needs the camera seen for 6 s, then gone for 3 s, and the dump asks for a confirmation that the switch is on MOVIE.

**Part 4 (NTSC, og2560):**
- Proxy Recording works in all three settings (XAVC S HD 1280 × 720, XAVC HS HD 1920 × 1080 at two rates); the proxy holds the whole 3:2 picture squeezed into 16:9, same frame count as the main clip.
- SteadyShot **Dynamic Active** works: view first scaler 5486 × 3658 = 3840 × 2560 / (1 − 19660/65536). So **19660 is Dynamic Active's margin word (30%) and 7208 Active's (11%)**, both applied with the switch word at 3. XAVC S 4K takes Dynamic Active and proxy at once.
- **A frame-rate change (24p → 60p) with the patch applied restarted the camera.** Dump `230710` on STILL: every site stock, L19's main-processor sites too (a crash restart clears them, the power switch does not); kprint: CAM_VD_SEQUENCE, data abort, pc 0x507dae, lr 0x507da1, DFAR 0: the forced "S-Ele Refresh ng" exception; the snapshot image survives the restart (`SOLID_SSHOT`, 11,263 non-zero bytes).

**This publish:** the report prints kprint's exception record, names the margin (Active / Dynamic Active), says when the saved view is of another mode (the camera was not on MOVIE), and names P5/Q5 in a dump from mode 0x880's record. `fx2_apply.py` asks for XAVC S 4K 25p on PAL, gives the closing note the family's rate, warns against frame-rate changes, and on macOS says to quit Lightroom, Photos and Image Capture. APK 0.6. No library changed.

**Open:** heat over long recordings (a 30–60 min PAL run is under way); why the SteadyShot margin's view/records mismatch runs while L5 + L16's crashed; HDMI 2160p.

## 5.7K (5760 × 3840) and XAVC S-I (2026-11-27, issue #7; built and emulated, not yet run on an FX2)

The A7 IV's real 5.7K state (its `open_gate_apply_57` default: F906, 300 Mbps F970, M = 1 F981/F986, MP4 headers F989) on the FX2: L13, **K5**
(PAL **J5**), **K16**, **K19**, S16. XAVC S-I 4K is one more encoder step on top of either state: **I19** (3840 × 2560) or **G19** (5760 × 3840).

**Sensor side, K5 / J5** (`og57n_fx2_v1`, `og57n880_fx2_v1`; the A7 IV's `og57n_v1` / `og57n880_v1` through `build_og_fx2.py`): the squeeze
designs' 11 cells and stored record (identical to L5's / Q5's), with the two picture records that make the first scaler give 5760 × 3840. NTSC
and PAL share the records.

**Output side, K16** (`og57cp_fx2_v4`; the A7 IV's `og57cp_v4`), five words:

| RAM | Stock → new | What |
|---|---|---|
| 0x509e44 | `0221002c` → `0421002c` | one instruction of the FX2's split rule (0x509df8): four scaler units for the full-frame 4K movie modes, as stock for every other mode |
| 0x24b9c2c | 0x24bbc28 → 0x24bbd00 | id table row of id 0x446 (unopenable): key list → id 0x498's (key 0x5f2, 30,824,400-byte units) |
| 0x24b9c28 | 0x446 → 0x43f | the same row: id 0x43f, the id the FX2 asks for an output plane above 13,271,040 bytes (it has no row of its own) |
| 0x18f60fc | 0x2d9 → 0x43f | size table, the 4K entry's buffer id |
| 0x18f60f8 | 3840 × 2160 → 5760 × 3840 | size table, the 4K entry's output size (written last) |

Until kit 1.4 (`og57cp_fx2_v3`) the first word was the unit-count setting itself, 0x18f62e8, 0 → 3. That byte lies in a block the camera saves (item 0x30072: stored at a
switch-off, loaded at every start), so it outlived a battery pull, and with 3 the rule ends in its FATAL for modes that run on fewer units (found by jeromykovatana,
fx30-open-gate-test issue 31). `units0_fx2_v1` (U16C, the last step of the put backs and `clear_5.7k_setting`) puts it back to 0 if it reads 3.

Guards: 48 bytes of the rule's code around the instruction, the id row before, id 0x498's row and key list, the size entry before. In the FX2's own memory manager (emulated) id 0x43f then opens one 30,824,400-byte unit (5760 × 3840 × 1.25 = 27,648,000),
and the other 4K movie ids still open.

**The FX2's first-scaler override** (`emu_rcinput_fx2.py`): with K5 + K16 the view's first scaler is 5760 × 3840, equal to the records', output
5760 × 3840, in mode 0x8c0 and in mode 0x880. With SteadyShot Active the margin would ask for 6472 × 4314: the tests ask for SteadyShot Off.

**Checks:** `emu_fx2_write.py` 118 (K5 / J5 on real NTSC / PAL record pages, refusals across families and designs, K16 on a model with the FX2's
id rows, the allocator after K16); `emu_rcinput_fx2.py` 14. The read helper is unchanged (fx2read_v5): the 5.7K records read OTHER with their
bytes printed, and the PC names them (K5 / J5) by SHA-256; the report shows the output size from the size word.

| Library | SHA-256 |
|---|---|
| K5 | `fb776e4a` |
| K6 | `2acafe84` |
| J5 | `189f919a` |
| J6 | `61f5e86d` |
| K16 | `a175e9a5` |
| K17 | `a50174f7` |

**Encoder side, K19** (`ogfile57r300m1_fx2_v4`; the A7 IV's `ogfile57r300m1_v4` through `build_og57.py --rate300 --m1all --meta --build fx2_101`):
296 av-cam sites (58 descriptor, 116 profile, 33 rate, 29 level, 29 PredMode, 29 MParam, the unit-type row 3, the clip row) and 14 libmpr sites
(the four 4K combination rows as 5760 × 3840, the HEVC edit-list start, nine MP4 size sites). Every site's old and new bytes equal the A7 IV
design's, kind by kind; only the clip code differs (23 on the FX2, as on the A7C II).
- The HEVC edit-list start: 0x11e40c `csel w0, w1, w0, ls` → `mov w0, #0` (the only match of the A7 IV's four instructions); `m_vpcSt` at 0x2e3898.
- The MP4 size sites: the A7 IV's nine at −0x37b4, each unique by 32 bytes of context (the 4K kit's two heights among them, unchanged).
- **M19** (`ogfile57r300m1_fx2_v3`) is the same without the nine MP4 size sites (`--no-meta`); K20 puts back either.

**XAVC S-I 4K, I19 / G19** (`ogfilesi2560_fx2_v1` on top of L19, `ogfilesi57_fx2_v1` on top of K19; the A7 IV's `ogfilesi2560_v1` / `ogfilesi57_v1`):
the FX2's S-I 4K descriptors (indices 110, 111, 113, 114: 25p and 23.98p, profile keys 105205/105206/105208/105209 with their 205xxx twins),
16 + 1 and 24 + 1 sites; neither touches a site of the step it goes on top of. Without the S-I step no S-I descriptor answers the open-gate size:
the "REC stops at once" of issue #7.

**Emulated on the FX2's own code** (`build/run_og57_si_emu_fx2.py`, 34 checks; `emu_elst_site_v3.py --build fx2_101`, 336 cases;
`emu_mp4_meta.py --build fx2_101 --both`, 432 requests):
- the encoder request becomes 5760 × 3840; the FX2's descriptor matcher finds each changed descriptor at that size and every other request as before;
- the memory: the 5.7K picture asks unit-type row 3, whose blocks hold the codec's need (CD 4.98 MB, LD 88.5 MB, multi 12.8 MB); row 2's order would not;
- the builder's own rules on the FX2's tables: the two-core rule against Sony's profiles, PredMode = MParam in all 691 descriptors, Sony's M = 1
  two-core profiles, 11 profiles at 97 Mbps or more given the 300 Mbps figures;
- the edit list: HEVC from one frame to none; AVC, intra and the other path unchanged;
- the MP4 writer: every request the stock writer accepts answers as the A7 IV's, stock and at both sizes;
- S-I: unit type 4 holds the intra need (CD 44.3 MB at 4K, 99.5 MB of 100.8 MB at 5.7K), comb 9's headers say the state's size.

**Write libraries** (`emu_fx2_write.py`, 135 checks in all): K19 / K20 / M19 apply, put back and refuse L19's state (and L19 K19's); I19 / G19
apply on top of L19 / K19 without touching them and come off again.

| Library | SHA-256 |
|---|---|
| K19 | `27278ae5` |
| K20 | `24c7b0be` |
| M19 | `9d78d348` |
| I19 | `2aa88118` |
| I20 | `1065aa61` |
| G19 | `a17334c4` |
| G20 | `37f042b8` |

**Targets** (`fx2_apply.py`): `og57` = L13 K5 K16 K19 S16 (PAL: J5), `og2560si` = og2560 + I19, `og57si` = og57 + G19; `putback-57`, `putback-2560si`,
`putback-57si`; `--no-meta` takes N19 / M19. Launchers `open_gate_5760x3840_test`, `_pal`, `open_gate_3840x2560_si_test`, `open_gate_5760x3840_si_test`
and their putbacks; app 0.7.

**Not known:** anything of it on an FX2; the request word +0x88 a real recording sends (the emulation uses 3, the 4K path that records); 5.7K
with SteadyShot Active; in-camera playback of 5.7K (it does not play on a stock player: "In-camera playback of 5.7K clips" below); 3840 × 2560 S-I (not run on the A7 IV either; 5.7K S-I was, F1014).

## The De-Squeeze Display menu: kit 1.0 (2026-11-29; built and emulated, not yet run on an FX2)

The A7 IV's `dsqmenu_v7` (nine choices, movie and stills, one setting for both, a custom key) is ported as **`dsqmenu_fx2_v1`**: step
**U37**, put back **U38**. Its full write-up is `windows/tools/modding/fx2/FX2_PORT_DSQMENU.md`.

**The menu branch.** The FX2's appFw.so has the A7C II's menu code, not the A7 IV's:
- the option rows (0xb8 bytes) and the leaves are in the data segment (RELRO), not in the first segment;
- the column comes from the product index: the FX2 is index 0, so menu_item 25 and column 0.

Sony's own De-Squeeze Display is shown in column 0 (leaf 1057, rows 3169–3171: Off / 1.3x / 2.0x, setting 0x7ef). The design replaces its
three rows with nine:
- rows 3169–3171 and six donor rows (1556..1551 of the hidden Angle leaf), re-labelled: value 0..8, setting 0x7ef, group 1045 in the
  start-up option map;
- the leaf's row pointer goes to a nine-row copy inside the block, its get / set / commit / availability pointers go to the block, and its
  count goes from 3 to 9;
- the custom key: slot 5 of the Display Option group (data index 0x421, the key types of Gamma Disp. Assist Typ.); the key opens the
  selector, screen 0xd4;
- the events: Viewfinder Magnifi.'s pair, a leaf that is hidden on the FX2, mapped to menu id 1045.

The six new texts (2.25:1, 2.55:1, 1.33V, 1.5V, 1.6V, 1.7V) are runtime text records, made through libObj as on the A7 IV.

| Kind | Count |
|---|---:|
| first-segment sites (custom keys) | 3 |
| data-segment sites | 13 |
| label slots | 12 |
| relocated pointers | 20 |
| start-up map values | 8 |

**The block** is 6,120 bytes, the same code as v7 with this build's constants. On each choice it writes the coprocessor's preview lines
through Sony's own DMA, then asks for a new layout, as v7 does.
- Movie: the fit word 0x1f9eec, which the screen step S16 also sets; the ratio constants 0x1fa35c / 0x1fa360, in this branch's
  conditional form; frame entry 8 of the three frame tables.
- Stills: the shortcut 0x1f9e9c, picture 1's fits 0x1f9f00.., picture 5's constants 0x1fa370 / 0x1fa374, picture 1's tbb byte
  0x1fa33f, frame entry 5.

The FX2's own fit function (0x1f9e98) and ratio function (0x1fa328) were run in Unicorn for every state: every rear-panel, EVF and HDMI
rectangle equals the A7 IV's. The 3:2 state is exactly S16's, so the menu needs S16. Without S16 the block refuses the movie lines and
writes nothing there.

**Sony's own De-Squeeze is set to Off.** While setting 0x7ef is on, the layout (0x1fa42c) uses Sony's de-squeeze calculator 0x1fa0c0
instead of the ratio function, which would hide the new lines. So at each choice the block works in this order:
1. It checks the first eight code words of Sony's getter (0x1ee31dc) and commit (0x1f671cc).
2. It calls the getter.
3. If the setting is on, it calls Sony's commit with the Off row (3169), as Sony's menu does when Off is picked.
4. It calls the getter again.
5. It writes the lines.

The menu machine runs the real block in the camera's own menu code. There it called Sony's real getter and Sony's real commit(3169),
which gave value 0 and called Sony's apply with 0. That apply needs run-time objects and was stood in. Whether the coprocessor follows
at once is a camera question. The setting stays Off after a battery pull, because Sony's commit stores it.

**The helper:** the A7 IV helper's levels 36–38, from the same `readcheck.c` with `-DPB_H=helper_pp/expected_pb_dsqmenu_fx2_v1.h`
(written by `helper_pp/gen_pb_pp.py`).

| Library | Bytes | SHA-256 |
|---|---:|---|
| U37 (apply) | 35,400 | `e8737c57` |
| U38 (put back) | 33,792 | `38c82cf2` |

The published `helper/readcheck.c` is the map's with the research-only levels 39 and 40 cut out. The publish builds U37 and U38 again from
it and checks them byte for byte. Because the label slots are in the data segment here, a second U37 before the first menu use says DONE
rather than NOTHING TO DO. That is harmless.

**Checks, all passing:**

| Check | Result |
|---|---|
| the block, emulated | 245 cases |
| the menu machine (the camera's own menu code with the design and the real block) | 18 checks |
| the earlier menu study, A7C II and FX2 | 19 / 19 each |
| the library checks | 25, 27, 26 |
| the helper on a model of the camera application | 89 checks |
| the kit: `--dsq-menu` forms as dry runs (one simulated session each), the refused forms, the app's checks | pass |

**Put back.** U38 restores every menu site and leaves the block mapped. The preview lines stay at the last choice, so **choose 3:2
first**: S17, the screen step's put back, checks those lines and refuses any other state.

**Not known:**
- anything of it on an FX2;
- whether this branch shows the texts written into the rows (it does on the A7 IV);
- Sony's apply with Off, and the coprocessor's response to it;
- whether Sony's de-squeeze also takes over on stills (two conditions of 0x73518c are unresolved; the block sets it Off in both modes);
- the frame widgets on the rear panel, as for S16.

## What the FX2 is

- **The sensor is the A7 IV's.**
  - The FX2 has the A7 IV's 30 drive modes in the same order, with two more inserted at index 25 (0x2821, 0x28c1). Modes 0x880 (25p) and 0x8c0 (23.98p) keep their indices 9 and 10.
  - The per-mode tables the design touches are the A7 IV's rows: crop, stream-0 and stream-1 windows, LC, read-out (fields 0–17) and the column map.
  - The register matrix is the A7 IV's (129 rows of 24 bytes + a zero row) but for each row's leading pointer, which is relocated.
- **The image processor's software is the A7C II's build** (the A7 IV's code, newer):
  - read-out rows of 20 bytes;
  - 4K timing rows with HMAX 500 (0x8c0: VMAX 3000 at 23.98p; on the 50 Hz table 0x8c0 is 24.00p);
  - stored drive-parameter records of 0x170 bytes;
  - one picture-record pair shared by modes 0x880 and 0x8c0;
  - the DMM layouts numbered 0x8c / 0x8d.
  - Its own calculator gives stored records equal to the A7C II's for all 29 modes the two share but 0x8000.
- **The main processor is the A7 IV's:**
  - libmpr's MP4 writer is the A7 IV's code moved by −0x37b4;
  - av-cam holds the A7 IV's unit-type table, descriptors in the A7 IV's layout (691 rows), profiles and decode set-up;
  - the codec firmware is the same file, and the main-processor memory map is the A7 IV's;
  - av-cam is reserved at physical 0x401000000.
- **USB route:** `libsencore.so` holds the A7 IV's three login keys. `DeviceInfo.xml` is the same file on every body, so the helper checks which camera it is on: the hashes of three libraries and four code pages.

## The steps (A7 IV → FX2)

| Step | FX2 design | A7 IV design | What |
|---|---|---|---|
| L13 / L14 | `dmmwb4688_fx2_v1` | `dmmwb4688_v1` | raw write buffer: 4 words of the DMM's RAM copy |
| L5 / L6 | `ogsq_fx2_v1` | `ogsq_v3` | sensor full height, 13 sites (6,024 bytes) + 31 bytes of the stored record |
| L16 / L17 | `outsz2560_fx2_v1` | `outsz2560_v1` | output size, 1 word |
| L19 / L20 | `ogfile2560_hs_s_fx2_v2` | `ogfile2560_hs_s_v2` | encoder: 101 av-cam + 4 libmpr sites + 2 MP4 height instructions |
| N19 | `ogfile2560_hs_s_fx2_v1` | `ogfile2560_hs_s_v1` | the same without the MP4 heights (`--no-meta`; put back by L20) |
| S16 / S17 | `lcd32dsq_fx2_v1` | `lcdfill_v2` + the FX3 kit's de-squeeze idea | rear screen 3:2 + focus frames + De-Squeeze Display ratios, 18 words |

There is no C step (the FX2 has its own De-Squeeze Display) and no playback step (see "Playback").

### L13: raw write buffer (`dmmwb4688_fx2_v1`)

- **Why it is needed.** Id 0x43e (key 0x57f) holds four records of 27,864,320 bytes (7040 × 3958), as on the A7 IV. On the A7 IV that was the limit of the first stage, and a full-height stage of 4,688 rows restarted the camera until the buffer was enlarged.
- **The layouts** are numbered as on the A7C II: steer 0x8c, grow 0x8d, parent key 0x6fa (4 × 73,400,320).
- **The DMM module did not move as one block** (the A7C II's did): every function was matched one by one.
- **RAM copies:** unit records at 0x247e6dc, each table the A7C II's − 0xfea48.
- **Sites:**
  - 0x24838c8 and 0x24838dc: size 27,864,320 → 33,003,520;
  - 0x2483860 and 0x2483874: key 0x57f → 0x8fe.

  Parent records are 0x2481440, 0x2481454, 0x24814b8 and 0x24814cc. Busy keys: 0x57f, 0x634, 0x635, 0x8fe.
- **Helper constants:** DMM globals page 0x192f000, workspace +0xc28, unit objects +0x77c.
- **Emulated in the FX2's own allocator:**
  - six 33,003,520-byte write buffers fit, inside their parents;
  - 0x4b7 and 0x4b8 still open, and a seventh write buffer is refused;
  - everything frees;
  - written while a stock-division unit is in use, the change has no effect, and the level refuses in that state.

### L5: sensor side (`ogsq_fx2_v1`)

| Table | A7 IV 6.02 | FX2 1.01 | Note |
|---|---|---|---|
| mode ids | 0xc98330 (30) | 0xe944b0 (32) | the A7 IV's + 0x2821, 0x28c1 at index 25 |
| geometry rows (row 6 changed) | 0xc3dc40 | 0xe40700 | the first 16 rows equal |
| crop | 0xc983a8 | 0xe94530 | |
| stream-0 / stream-1 window | 0xd95aac / 0xd95f20 | 0xf98f24 / 0xf993e4 | rows of 0x880/0x8c0 equal |
| LC | 0xd96394 | 0xf998a4 | |
| read-out | 0xd96538 (18-byte rows) | 0xf99a64 (20-byte rows) | fields 0..17 equal |
| sensor column map (0x8c0: 6 → 5) | 0xfb401c | 0x11eb190 | |
| register matrix | 0xfb33ec | 0x11ea560 | equal but for the rows' pointers (shadow 0x12fe864..) |
| timing 60 / 50 Hz | 0xc98ab0 / 0xc98d80 | 0xe94cb0 / 0xe94fb0 | not changed by the design |
| 0x8c0 picture records L / R | 0xbf7638 / 0xbf81f0 | 0xdf9958 / 0xdfa510 (shared with 0x880) | the A7 IV's design records with +0x328, +0x3b8, +0x948..+0x950 kept as the FX2's |
| record selector | 0x255988 | 0x27ab64 | emulated: 0x8c0 and 0x880 → the pair above |
| drive-parameter calculator | 0x348ea4 | 0x3d3024 | |
| table map (constructor caller) | 0x89a07e | 0xa0fa1c | |
| stored records | 0x1fd1224 (0x15c) | 0x24dd92c (0x170) | mode 0x8c0 at 0x24de78c |
| sensor object; drive-parameter pointer | 0x12b9ce0; control +0x684 | 0x1750860; **control +0x6ac** | the FX2's control object puts every field 8 bytes on from the A7C II's |

- **The stored record.** With the design's cells, the FX2's own calculator gives the A7C II port's records exactly, stock and patched: 31 bytes differ, with the vertical sampling ratio 27/32 at +6/+7 (`evidence/fx2/ogsq_fx2_v1_drvparam_records_emu.json`). No other mode's record changes.
- **PAL.** `ogsq880_fx2_v1` (mode 0x880, 25p) is built and emulated as well. Since the fifth kit it is step Q5, and its real-rows form P5 (see "PAL works").

### L16: output size (`outsz2560_fx2_v1`)

- **The set-up 0x4ff894 is not the A7C II's relinked.** It reads a second settings block (0x196aa58), and its fields after +0x1c are moved by 4.
- **Run in emulation:**
  - the table at 0x18f60b0 holds the A7C II's 16 entries;
  - the reader 0x51fca6, case 3 (UHD), loads 0x18f60f8.
- **Site:** 0x18f60f8, 3840 × 2160 → 3840 × 2560, with two guards.
- **Output buffer:** id 0x2d9 is 9 × 13,271,040 bytes, so 3840 × 2560 fits at format code 2 (the A7 IV's).

### L19: encoder side and MP4 headers (`ogfile2560_hs_s_fx2_v2`)

| What | A7 IV | FX2 |
|---|---|---|
| libmpr `g_videoParamComb` | 0x2d32b8 | 0x2cdc58 |
| MP4 track config / stsd / PROF / tkhd | 0x222b18 / 0x2240cc / 0x225db8 / 0x226108 | 0x21f364 / 0x220918 / 0x222604 / 0x222954 |
| MP4 height, AVC / HEVC (`mov w6, #0x870` → `#0xa00`) | 0x222b90 / 0x222bdc | 0x21f3dc / 0x21f428 |
| av-cam unit types / descriptors | 0x38389c / 0x38393c (689) | 0x3acf90 / 0x3ad030 (691 × 0x90) |
| profile tables | 0x39bccc, 0x3b32cc | 0x3c54e0 (376), 0x3dcde0 (315) |
| clip-format table | 0x381af0 (code 16) | 0x3aaeb4 (code 23, as on the A7C II) |

- **The design.** The same 29 descriptors and 29 profiles with the A7 IV's attributes, 101 av-cam sites and 4 libmpr rows, plus the two MP4 height instructions.
- **Emulated on the FX2's own code** (`run_ogfile_emu_fx2.py`, `emu_mp4_meta.py --build fx2_101`):
  - descriptor matcher, clip matcher, memory class, codec memory, start-block builder;
  - 416 MP4 requests: every accepted one gives `tkhd`, `stsd` and PROF 3840 × 2560 with the stock profile id.
- **Sony's XML and the level labels are unchanged**, as on the A7 IV.

### S16: rear screen and De-Squeeze Display (`lcd32dsq_fx2_v1`, 18 words)

- **Panel shape.**
  - The rear panel-type byte is RAM 0x19d98cc (3 = 3:2), the viewfinder's 0x19d99fc.
  - Sony gives the monitor 1,036,800 dots = 720 × 480 = 3:2, the A7 IV's. Not read on a camera yet: the closing dump reads it.
- **Fill and frames: the A7 IV's `lcdfill_v2`, word for word.**
  - The fit function 0x1f9e98 and the three frame tables 0xf796d4 / 0xf7974c / 0xf797c4 are byte-identical to the A7 IV's.
  - Fit word 0x1f9eec: 3 → 0 (a 16:9 picture fills a 3:2 panel).
  - Row 1's 16:9 entry in each frame table: (0, 38, 640, 404) → (0, 0, 640, 480).
- **De-Squeeze Display.** The 1.01 menu sends codes 0, 1 and 5 (Off, 1.3x, 2.0x). The calculator 0x1fa0c0 uses fixed ratios for a 16:9 picture.

  | Code | Stock → new | Shows |
  |---|---|---|
  | 1 (1.3x) | 45/104 → 20/39 | 1.95:1 |
  | 5 (2.0x) | 3/8 → 1/3 | 3:1 |
  | 3 (1.65x, not in the menu) | 15/44 → 15/37 | 2.47:1 |
  | 4 (1.8x, not in the menu) | 5/12 → 10/27 | 2.7:1 |

  - **The 2.0x centre-4:3 input crop is off:** 0x721e3c's two code tests → `cmp r0, #6` (never; codes ≥ 6 are refused by the input command).
  - **The FX2-only output rectangle 0x7214b6** for codes 4/5 gets the same change.
- **Emulated on the FX2's own functions** (`emu_lcd_fx2.py`, 30 cases):
  - the live view on 720 × 480 becomes (0, 0, 720, 480);
  - de-squeeze gives 1.957 / 3.000 / 2.466 / 2.687;
  - the crop is off;
  - the focus-frame check 0x128438 accepts the patched view with the patched tables.

### Playback: no step needed (static)

- **Ordinary MP4 clips.** For them the FX2's decode create-ch takes row 0 of its table 0xc0aed0, 7690 × 4320 (`mov x23, xzr` at 0x229044), with the 8K memory ids 0x47c / 0x47e (0x228ad0). That is the A7 IV's behaviour, and the A7 IV plays its 3840 × 2560 clips.
- **The 4K row** is used only for clip type 14, which the type maker 0x23a2a4 makes only for formats 0x26 / 0x27, as on the A7 IV.
- **The FX3's fault** (the 4K row always) is not in this firmware.
- **Ran:** 3840 × 2560 clips play on an FX2 without a step (issue #5). 5760 × 3840 clips do not: see the next section.

### In-camera playback of 5.7K clips: PL19 / PL20 and PL29 / PL30 (2026-12-16)

Forms `play57` = K19 PL19 PL29, `putback-play57` = PL30 PL20 K20. Launchers `playback_5760x3840`, `playback_putback_5760x3840`. Designs `play57_fx2_v1` (PL19), `play57end_fx2_v1` (PL29). File offset = load offset in libmpr.so; av-cam.bin addresses are file offsets.

**Ran:** K19 + PL19 on one FX2 (1.01, NTSC), 2026-12-16. A 5760 × 3840 XAVC HS 4K 23.98p 50M 4:2:2 10-bit clip of 300 pictures played smoothly with sound and filled the 3:2 rear screen, then "Movie file error. Cannot play back.". A 3840 × 2160 clip before it ended cleanly. PL29 was made from that run's log.

K19 + PL19 + PL29 on the same camera with the same two clips, 2026-12-17: the 5.7K clip played to its end with no message. The camera's log: 300 decoded, 300 displayed, one "exec set_picture failed (1>0)" for picture 298 (counted from 0), no underflow error, then DEC_STREAM_END. The 3840 × 2160 clip: 168 of 168, DEC_STREAM_END, no late picture. One run, one 5.7K clip.

**Why a 5.7K clip does not play**
1. **The open, libmpr.so.** The profile check 0x221f48 knows no 5760-wide clip and returns 3, so the open function 0x2257f4 and the properties function 0x225598 refuse it. K19's words at 0x221f74, 0x2223b0 and 0x2223f4 remove that while K19 is in memory.
2. **The stream type, libmpr.so.** 0x10c94c (`XavcsMovieReader::ConvertLibSizeAndFrameRateToMprStreamProperty`) turns width, height and rate into a type. For 5760 it returns 0. Its 8K branch compares the width with 7680 (0x10ca00, `mov w0, #7680`) and returns 0x3c (23.976p) or 0x3b (25p, 29.97p).
3. **The start, av-cam.bin.** 0xe3078 ignores the error of 0xe32f4 for type 0 and still sends the decoder a start, with the size 0 × 0. The frozen picture, glitches or stuck playback that FX2 owners saw fit that [inference].

**PL19, the change.** One word: 0x10ca00, `5283c000` (`mov w0, #7680`) to `5282d000` (`mov w0, #5760`). The decoder is then started at 7680 × 4320, 10-bit. The buffers and the picture size use the clip's real 5760 × 3840: 7,200 bytes a row in format 13, 27,648,000 bytes a frame, in a 30,824,400-byte buffer.
- The function has one caller, 0x1133d0 in the playback reader, so recording does not use it.
- A 7680-wide clip gets type 0 while the word is in.
- Only the width is compared, so 5760 × 4224 gets the 8K type too.

**On top of K19 only.** PL19's 11 guards are the code around the word, its one caller, K19's three words above and K19's clip row in av-cam.bin (0x3aaec8: 5760, 3840, 23). It therefore refuses a stock camera, M19 (`--no-meta`) and every other encoder state. `gen_fx2_write.py` compares such guards with the 1.01 files as the named step leaves them (`guards_from` in the design). **PL20 goes before K20:** K20 does not know the word. If K20 ran first, the words stay and PL30 and PL20 refuse. `play57` followed by `putback-play57`, or a battery pull, clears that.

**The forms.** Both start with the read-only check in the same connection, with a stricter rule than VERDICT READY: every coprocessor site must be stock (the two stored records are judged by the designs' bytes), and the encoder side stock (`play57` only) or exactly K19's. K19 alone is a mixed state for recording, so the texts say STILL only and end with a battery pull. The check does not read 0x10ca00, nor PL29's words, so it cannot tell K19 alone from the whole `play57` state. It does not see the S-I steps (G19, R19) or the HEVC 25p words of appFw.so (rdD, s25D) either.
- **Left out:** the same on top of the full 5.7K state. The libraries would take it, but K16 gives the recorder the same kind of large buffers that playback needs [not traced], so the first test keeps the coprocessor stock.
- **Left out:** a level 18 (read-only) build. The kit ships none for its other steps, and the four libraries report every guard themselves.
- **Left out:** the desktop window and the Android app. The window's general hints end with "set MOVIE", which is wrong here.

**PL19 / PL20, checked offline**
- `emu_fx2_write.py`, on the real libmpr.so and av-cam.bin: apply on K19 (one 4-byte write), again, put back byte for byte, again; refused on stock and on the states of M19, L19 and N19; refused with any one byte of the 11 guards or of the word wrong (132 runs for each library); a lost write is undone.
- The player's functions on the memory K19 + PL19 leaves: 0x10c94c gives 0x3c at 23.976p, 0x3b at 25p and 29.97p, and 0 at 24.00p, 50p and 59.94p; seven other sizes as on stock; 0x2257f4 and 0x225598 accept a 5760 × 3840 clip and treat 3840-wide ones as on stock (the header parsers are replaced by made-up values).

**Not known**
- What the decoder firmware and the coprocessor's shrink hardware do with this size [not traced]. They handled the one clip that was played.
- Whether two transfer buffers (id 0x489) are enough. A failed request there is an error, not a wait, so playback could stop after a few frames.
- Whether the copy to the main processor is fast enough: about 663 MB/s at 23.976p, 691 at 25p and 829 at 29.97p. Stock 4K 59.94p needs 746, so 29.97p is above anything shown to work.

**Clips that must stay away from it**
- **8-bit 5.7K and `--no-meta` files:** the frame fails av-cam's size check (0x24d210) after its buffer was taken off the queue, and the buffer is not given back: lost until the battery is out [inference].
- **Database repair:** a stock repair path (0xbe06c) can delete the database entry of a clip that does not open, and a 5.7K clip does not open without K19. When Sony runs it is not traced. So: never "Recover Image DB" on such a card.

**Credit.** Athiril found the cause of the FX3's 3:2 playback limit, and Seibeltron made the working FX3 fix. The FX2 words are new. PL29's way of writing is the FX3 kit's.

### The error at the end of a 5.7K clip: PL29 / PL30

All addresses are file offsets in av-cam.bin.

**The run above, from the camera's own playback log.** The 3840 × 2160 clip ended normally. The 5.7K clip played until 298 pictures were handed over and ended in DEC_ERROR 0x1D. The decoder had decoded all 300 and skipped none. (The log was read with a separate read-only tool that is not part of this kit.)

**Why**
1. **The check.** 0xfc920 hands over one picture every two ticks (41.7 ms). If pictures are still expected and none is there, it counts up (+0xfcb90) and compares with a limit (+0xfcb98). Above the limit it returns 2, and its caller 0xece40 raises the error.
2. **The limit is 0.** 0xfa51c sets 3 only for a codingType other than 0. The log has codingType 0, and cnt_underflow=1 in the error line.
3. **The miss was 1.6 ms.** Picture 298 (counted from 0) was needed at 86.3070 s and reported at 86.3086 s. Picture 299 was reported at 86.3299 s. The next turn would have been at 86.3487 s, so both were usable.
4. **There is no reserve.** The log shows 9 large buffers in rotation, each kept about 295 ms by the display side. A copy starts only about 80 ms before its picture is due. Of 3,240 buffer requests 2,940 were turned down. The 4K clip's copies started about 581 ms ahead.
5. **Why the last two copies were slow** (82 and 62 ms instead of 41 to 43) is [not traced]. The decoder stop went out 0.7 ms after the last copy was ordered, with two copies running. Picture 298 was already over its usual time by then, so the stop is at most part of the reason [inference].

**The change.** Three instructions, so that the limit is Sony's plus (label height / 4096, rounded down):

| Offset | Stock | New |
|---|---|---|
| 0xfcb1c | `52a001e9` mov w9, #0xf0000 | `7850c3aa` ldurh w10, [x29, #-0xf4] (the label's height, +0xfca80) |
| 0xfcb20 | `72997309` movk w9, #0xcb98 | `b9400ac9` ldr w9, [x22, #8] (Sony's limit) |
| 0xfcb28 | `b8696a89` ldr w9, [x20, x9] | `0b4a3129` add w9, w9, w10, lsr #12 |

- The label is what the player was started with: 7680 × 4320 for a 5.7K clip with PL19, 3840 × 2160 for the normal clip (both in the log). So the limit rises by 1 for these clips only. It stays the same for every height below 4096.
- **It tolerates the late picture, it does not prevent it.** Two missed turns in a row are still the error.
- Not chosen: the fixed limit 3 (one word, but for every clip); sending the decoder stop after the last copy (every clip, and no help if the decoder gives its last pictures only on the stop); a larger decode-ahead target (the buffers are the limit); ignoring the error (a real stall would then hang).

**How it is written.** `helper/readcheck.c` levels 29 / 30, made for the FX3 kit's playback step: the code page mapped through /dev/mem without O_SYNC, as K19 maps its tables; one aligned 32-bit store for each instruction; the data cache cleaned and the instruction cache invalidated on every processor; everything read back through the kernel's own view. The FX3 kit's README says its playback form ran on an FX3 (2026-11-29). **It is the first FX2 step that changes av-cam.bin's code; K19 changes its tables.**
- **Guards:** every other byte of the page 0xfc000, K19's clip row (0x3aaec8), and in libmpr.so PL19's word with all its guards. The last is new in `readcheck.c` (`ad_below`, only with `-DMP_H`). The other libraries rebuild byte for byte.
- **Half-written states** are harmless: each mix of old and new words reads only inside the player's object. Still, apply it on STILL with nothing playing.
- **PL30 goes before PL20 and K20,** because it wants PL19's and K19's words in memory. If PL19 failed and K19 is alone in memory, `putback-play57` therefore stops at PL30 with nothing written: battery out for 10 seconds (or `open_gate_putback_5760x3840`, whose K20 knows that state).

| Library | SHA-256 |
|---|---|
| PL19 | `da0b1fcf` |
| PL20 | `82154853` |
| PL29 | `ea235beb` |
| PL30 | `2cdc91e3` |

**PL29 / PL30 and the forms, checked offline**
- `emu_fx2_end.py`: 40 cases. Apply, again, put back, again; each write lost in turn; a half-written state; refused on stock, on K19 alone, with any one byte of the code page wrong (4,096 runs for each library) or of the other guards (132 runs), with an unsuitable instruction cache, and with a mapping denied.
- Both whole forms, NTSC and PAL, through `fx2_apply.py`'s live path on the simulated camera, with every library executed on one shared model memory: stock to the `play57` state and back to stock byte for byte; a lost write in PL19 or PL29 is undone and stops the form. Stopped at the check, with nothing written, for 26 other states of each family.
- **The recorded play, replayed** through Sony's 0xece40, 0xfc920 and 0xeadcc with the log's times. Stock gives the camera's error at the camera's time after 298 pictures. Changed: all 300, 298 and 299 one turn late, then the normal end. A real stall at five places: the same error, one picture later. A normal 4K clip of 168 pictures: the same pictures, events and player memory after every call. Four other labels and no label, normal and search speeds: the same as stock.
- In that replay the sound, the screen hardware and the steps after the end test are not run. The clip's end time is a made-up value that fits the last picture.

**Not known:** what the rear screen shows during the empty turn; whether the sound stays in step for the last two pictures; whether other 5.7K clips are late by more than one turn. Not tested on a camera: 25p / PAL, 29.97p, H.264, long clips, HDMI and the viewfinder, other cameras, the put back.

## The kit

- **Helpers.**
  - `helper_fx2/fx2read.c` is `fx3read.c` with text changes only.
  - The write libraries are the A7 IV helper's levels 13/14, 5/6, 16/17 and 19/20 (readcheck.c, unchanged), with the FX2's tables and constants (`build_fx2_write.sh`).
- **Read-only emulation** (`emu_fx2.py`, 21 cases):
  - a stock FX2 reads READY and an applied one TARGET (also without the screen step, and with N19);
  - the A7C II, A7 IV and FX3 images are refused (DIFFERS, NOT READY);
  - without the av-cam reservation, av-cam.bin is not read;
  - with an existing result, nothing is done;
  - the FX3, ZV-E1 and A7S III kits' check libraries say NOT READY on an FX2.
- **Write emulation** (`emu_fx2_write.py`, 50 cases):
  - apply, apply again, put back byte for byte, for every step;
  - foreign bytes, lost writes undone, a null records pointer, a mode not in the table;
  - every one of the 2 + 33 guards wrong;
  - L13 refused while the stock division is in use;
  - N19 → L20 and N19 → L19 (only the two heights written);
  - the A7C II, FX3 and ZV-E1 kits' sensor, DMM, words and encoder libraries write nothing on an FX2.
- **Scripts.**
  - `fx2_run.py` and `fx2_apply.py` are `fx3_run.py` / `fx3_apply.py` with this camera's libraries, pins, dump decoder and texts (the Still/Movie switch).
  - Apply: L13, L5, L16, L19, S16, then a read-only dump on MOVIE. Put back: S17, L20, L17, L6, L14.
  - Every library's `--selftest` and every launcher's `--dry-run` pass, also from the published tree.
- **Android app 0.1** (`android/FX2-OpenGate.apk`). Its Python side passed 8 checks on the APK's own payload: setup, both self-test sets (13 and 11 steps), four dry runs, and the apply refused without a READY check. Not run on a phone.

Library pins (fx2read_v1, 2026-11-25):

| Library | SHA-256 |
|---|---|
| check | `e3838945` |
| dump | `5008ec3a` |
| L13 | `c99682a3` |
| L14 | `15ec15af` |
| L5 | `72417443` |
| L6 | `ae85bce1` |
| L16 | `744dd7eb` |
| L17 | `d2d62a12` |
| L19 | `e2a69598` |
| L20 | `decff5bf` |
| N19 | `45a68ca5` |
| S16 | `dd8bb759` |
| S17 | `34075aa0` |

Full hashes are in `fx2_run.py`. A result belongs to this kit only if its header says `fx2read_v1` and each step's manifest names these libraries.

## The settings backup copy (2026-12-12)

`fx2_run.py backup` (launchers `backup_dump`) runs `fx2read.c` built with `-DDUMP=11`, library `libJit_fx2_backup.so`
(`0d740d69…`). It reads the check's `/proc` files and identity libraries, then `/setting/Backup.bin` (opened `O_RDONLY`), into the
usual result file; no coprocessor transfer, no `/dev/mem`, no site read. The PC saves the file as `Backup.bin` with its SHA-256, takes
it as whole only if the `== end N bytes` line follows exactly N bytes after the header, and keeps no piece of it in the manifest,
the report or the session log (the log's 12-byte USB read heads are dropped for this run). The file holds the owner's serial number,
MAC addresses, Wi-Fi password and names.

- **Caps.** `copy_file` stops at its cap with a "truncated" line; `put()` drops everything past `TOTAL_CAP` with no mark. A file of
  about 2.5 MB was seen, and a first build's 2 MB cap cut it. The file cap is now 4 MB and `TOTAL_CAP` 5 MB,
  which holds the seven `/proc` files and the maps at their own caps (832 KB) as well. A file of exactly 4 MB or more is reported cut off.
- **Checked:** the check, dump and the HEVC code steps rebuild byte for byte from the changed source (zig 0.13.0); emulation (a stand-in
  harness) shows the opened paths, no import call and whole copies up to 4 MB − 1; a result of more than 2 MB came back from an FX2 in one
  read with the earlier build. **Ran on a camera (2026-12-14):** one FX2 1.01 (PAL) answered with a complete 2,607,888-byte result in one connection, the whole 2,509,712-byte Backup.bin in it. **Not known:** the largest Backup.bin size on other cameras or settings.

## Not known yet

- **The PAL steps on a camera:** answered (issue #5): they work.
- **The vertical squeeze lever:** answered (issue #5). The squeezed files and the 3840 × 2560 files hold the whole sensor height: a frame and a full-sensor still have the same framing within about 2%.
- **The resize result block's address on the FX2.** Its neighbours moved by different amounts, so the dump decoder searches the resize pages (0x190c000..) for known sizes instead of reading one block.
- **The 4K format code:** read, 2 (the tester's dump pages, 2026-11-26).
- **The encoder request's word +0x88.** The FX2's descriptor matcher has an extra branch: with 2 or 5 it skips these 4K descriptors, so even stock would fail; the emulation uses 3, the A7 IV's path. The value a real recording sends is not traced.
- **The power switch:** answered (issue #5): it puts back the coprocessor steps and keeps L19.
- **Exposure, autofocus, HDMI, long recordings:** a 10-minute clip, HDMI and touch focus work (issue #5); heat over longer use is not known.
- **The rear panel type and focus-frame row 1** (carried over from the A7 IV). Only one of the three frame checks was emulated.
