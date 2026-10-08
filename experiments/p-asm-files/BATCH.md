# Assembly batch handoff

All 120 catalog rows are attempted together: **29 lifted / 47 weak C-body
alias obligations / 44 unavailable**. Static-call trampolines remain SC's lane.
WK's matched assembly-body replay: **27/29 compiled, seven named own-body
admissions**. Whole-image admission and closure-complete deltas are pending
WK's next completed run; compilation gains below are not admission gains.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Emit SHA256RNDS2 as a compiled arithmetic helper with one 40-byte private word packet; retain helper bodies in the assembly overlay | **+0 source admissions**. All 120 rows unchanged; matched WK replay **26→27 compiled, seven admissions unchanged**. `sha256_ni_transform` now reaches a nullable source-pointer rejection. Generated helper: one compiled, zero separate global-root admissions (nullable pointer); checked in caller context by the family test. Whole-image delta pending | One SHA family: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; aliased operands, legacy upper lanes, flags, unaligned inputs, full output and guards. Two SHA, 29 frame, 27 constraint and eight batch controls pass |
| Keep each scalar memory read as one stable LLVM word; retain base pointers for scalar MC memory operands | **+0 measured admissions**. All 120 rows remain **29 lifted / 47 aliases / 44 unavailable**; matched WK replay **25→26 compiled, seven admissions unchanged**. `copy_page_regs` now compiles and next fails the source `void *` size contract. Whole-image delta pending | One extended word/cache family: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; overlapping eight-word snapshots at byte offsets through inline constraints and file assembly. 29 frame, 27 constraint and seven batch controls pass |
| Bind unchanged original entry tail-jump ABIs before alternatives; emit PREFETCHT0/W through existing opcode descriptors; remove dead private-frame save/restore uses after promotion | **+0 measured admissions**. All 120 rows: **29 lifted / 47 aliases / 44 unavailable**; `copy_page_regs` gains IR; the word rule above subsequently removes its spill barrier. All emitted bodies replayed in WK: **25 compiled / seven admitted**. Matched WK replay of both remaining inline PREFETCH owners: **0→2 compiled / zero admitted**; stock rejects both own bodies without a terminating diagnostic. Whole-image delta pending | One extended cache/PREFETCH family: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; registers, flags, full memory, counted hints and balanced private-frame saves. Seven batch, 27 constraint and 28 file controls pass |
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

Latest evidence: `results/p-entry-tail-prefetch-all-20261008.tar.gz` (all
120 rows and CLI/WK-pass agreement), `results/p-entry-tail-prefetch-wk-20261008.tar.gz`
(all 29 compiler/stock checks), `results/p-entry-tail-prefetch-accepted-kvm-20261008.tar.gz`
(family execution), `results/p-entry-tail-prefetch-20261008.tar.gz` (paired image
inventories, both affected WK compiler/stock replays, controls and earlier failures).
Raw opcode rows now include function names for WK family replay. Preventing loop
unrolling did not resolve the copy body's spill stack; that experiment is unshipped.

Word-rule evidence: `results/p-mc-memory-order-all-20261008.tar.gz` (all 120 rows, CLI/pass agreement), `results/p-mc-memory-order-wk-20261008.tar.gz` (all 29 WK compiler/stock checks), `results/p-mc-memory-order-final-kvm-20261008.tar.gz` (one family execution), `results/p-mc-memory-order-20261008.tar.gz` (paired whole-image inventories, controls, source snapshots and intermediate failures).

SHA-rule evidence: `results/p-vector-words-all-20261008.tar.gz` (all 120 rows and CLI/pass agreement), `results/p-vector-words-wk-20261008.tar.gz` (all 29 source bodies plus the helper through WK), `results/p-vector-words-kvm-20261008.tar.gz` (family execution and canonical admission), `results/p-vector-words-20261008.tar.gz` (controls, frozen WK recipe, source snapshots and failed experiments). Normal subprogram finalization retains the helper's ELF symbol; omitting it failed in libbpf before verification. Freezing vector loads alone did not remove spill failures and is unshipped.
