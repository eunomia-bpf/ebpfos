# Assembly batch handoff

All 120 catalog rows are attempted together: **28 lifted / 47 weak C-body
alias obligations / 45 unavailable**. Static-call trampolines remain SC's lane.
WK's matched assembly-body replay: **25/28 compiled, seven named own-body
admissions**. Whole-image admission and closure-complete deltas are pending
WK's next completed run; compilation gains below are not admission gains.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Shared MC memory CMP/TEST operands, sign-extended immediates and read-only effects | Unmeasured in the whole image. All four affected callers replayed: **0→3 compiled** (`tasklet_unlock_wait`, `tasklet_kill`, `kbd_start`); `__x64_sys_ptrace` still reaches other x86 assembly. File batch unchanged | One family: **1,024 native/eBPF KVM pairs, zero differences**; canonical stock load. All widths, flags, immediates and surrounding bytes at fixed unaligned offset 1; variable-address admission remains open |
| Recover runtime C prototypes from LLVM memory intrinsics; propagate through exact ELF extents and decoded tail jumps | **+0 measured admissions**; six additional definitions emitted. Matched file replay **19→25 compiled; seven admissions unchanged**. Next barrier: stock global-function pointer-return ABI | One memory family: **1,024 native/eBPF KVM pairs, zero differences**; canonical stock load. Lengths 0–768, overlap, byte offsets, backward REP at 704 bytes; variable backward-REP bounds remain open |

Core prerequisites: `copy_mc_enhanced_fast_string` needs type-14 machine-check
recovery; `copy_from_kernel_nofault` and `sized_strscpy` need source exception
recovery; `_prb_read_valid` needs typed per-CPU pointer state; `__switch_to_asm`
needs the P7/P8 task-stack context. Existing ordinary memory effects cannot
represent these operations. Other file failures include an unproved SHA-NI
frame index, typed data relocations and missing caller ABIs.

Evidence: `results/p-memory-compare-20261008.tar.gz` (paired image inventories,
all four WK compiler replays, 27 constraint and 28 file controls),
`results/p-memory-compare-all-20261008.tar.gz` (all 120 rows, CLI/pass agreement),
`results/p-memory-compare-kvm-20261008.tar.gz` (family execution),
`results/p-memory-compare-kvm-variable-address-20261008.tar.gz` (rejected case).
The all-body IR matches `results/p-memory-prototypes-all-20261008.tar.gz`
byte for byte; stock checks are in `results/p-memory-prototypes-wk-20261008.tar.gz`.
Memory execution is in `results/p-memory-prototypes-kvm-20261008.tar.gz`.
Canonical IR/BTF/images are referenced, not copied. Earlier rules and raw
references are in the [history](../../docs/history/2026-10-08-assembly-batch-before-short-report.md).

Rerun: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
WK runs `ebpfos-asm-file-batch` before extracting the whole image's functions.
