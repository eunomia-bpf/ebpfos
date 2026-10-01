# KOperation round 18: current-build source entry

This round replayed the saved normal x86 Kbuild command for
`kernel/time/alarmtimer.c` in `.build/kernel-x86_64` with Clang/LLVM 18.1.3,
emitting LLVM IR for `alarm_timer_wait_running`. The existing function-closure,
strict KOperation, arena ABI, and optional round-17 line-location passes
emitted one BPF ELF. In this non-RT configuration, Linux's inline
`hrtimer_cancel_wait_running()` is `cpu_relax()`, so the source body contains
one `pause` KOperation and no memory access.

The guest image is the pinned round-16 `bzImage`, SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
The alarmtimer source and the relevant timer headers have no committed or
working-tree changes between the image's source commit and this compile.
Clang's debug records agree with BTF extracted from that **exact image** for
`k_itimer`, `alarm`, and `hrtimer` sizes and the `it`/`timer` offsets; see
[layout.tsv](layout.tsv). This samples the types on this path, not every
layout in the kernel. The exact image was built from a shared dirty checkout.

A real four-vCPU KVM guest reported Linux
`7.1.8-00193-g72237ebe70b9-dirty`. The stock verifier admitted the
pass-generated `f_probe_entry`; `BPF_PROG_TEST_RUN` executed it and returned
zero. The JIT image contained the bound native `pause; xor eax,eax` sequence
exactly once. The no-state-change result matches the source function's
`cpu_relax()` body. This is **one source-function execution**, not object
takeover or a differential test of the timer subsystem. Arena compat
isolation is not verification. Raw compiler and guest evidence is under
`results/p-kop-20261001/matching-image-18/`; the source Kbuild command is
saved there as `sources/kernel/time/alarmtimer/command.txt`.

The fixed 139-candidate loop was not rerun: its last measured result remains
**35 codegen, 0 verifier, 0 takeover**. A separate generic 8-byte BPF
function-alignment trial removed an observed inter-function padding slot but
did not resolve the `func_info` verifier rejection; it remains inactive.
Its raw output is under `results/p-kop-20261001/alignment-trial/`.

Next: compile a broader matching-image source set and account for typed
pointer provenance, indirect callback ABI, and `func_info` relocation. The
one-entry result does not establish whole-tree verifier coverage.
