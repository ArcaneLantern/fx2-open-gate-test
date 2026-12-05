"""Mac build wrapper for build_fx2boot.py (2026-12-02).

The firmware tree (work/extracted/fx2_101/...) is not on this Mac, so the targets that need its libraries
(libJit_fx2_X18..X23, fx2cp.so, libJit_fx2_X21.so) can't be compiled here. Those binaries are byte-identical
to what a full build would make (a zig cross-compile is deterministic), and they haven't changed, so this
wrapper reuses the on-disk copies and lets zig rebuild everything else: fx2hook.so, every libJit_fx2_W*.so,
every control library. That's exactly what the Rule-B + coldboot change needed.

Run with ZIG_CC pointing at zig on this Mac. ZIG_GLOBAL_CACHE_DIR/ZIG_LOCAL_CACHE_DIR must point into a
writable folder (the sandbox blocks ~/.cache).
"""
import os, sys, pathlib, hashlib

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))
import build_fx2boot as B

SKIP = {
    "libJit_fx2_X18.so", "libJit_fx2_X19.so", "libJit_fx2_X20.so",
    "libJit_fx2_X22.so", "libJit_fx2_X23.so",
    "fx2cp.so",
    "libJit_fx2_X21.so",
}

_real_cc = B.cc
def cc_wrapper(args, out):
    name = out.name
    if name in SKIP:
        if not out.is_file():
            raise SystemExit("STOP: %s not on disk and can't be built here (needs firmware tree)" % name)
        b = out.read_bytes()
        print("REUSE %s (%d B, sha %s)" % (name, len(b), hashlib.sha256(b).hexdigest()[:16]))
        return b
    return _real_cc(args, out)

B.cc = cc_wrapper
sys.exit(B.main())
