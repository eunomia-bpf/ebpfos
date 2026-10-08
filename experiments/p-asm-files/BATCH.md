# Assembly batch handoff

All 120 catalog rows are attempted together: **29 lifted / 47 weak C-body
alias obligations / 44 unavailable**. Static-call trampolines remain SC's lane.
WK's matched assembly-body replay: **27/29 compiled, seven named own-body
admissions**. Whole-image admission and closure-complete deltas are pending
WK's next completed run; compilation gains below are not admission gains.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Run the standalone all-body entry through WK's image-BTF descriptor-binding pass | **+0 WK admissions**: WK already binds these descriptors. The documented rerun now emits **29 bodies instead of 28** without manual PREFETCH IDs (`copy_page_regs` restored); all **120 rows: 29 lifted / 47 aliases / 44 unavailable**. CLI and WK reports/IR are byte-identical to the prior bound batch | One cache/PREFETCH family rerun: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; registers, flags and full buffer contents. Eight batch controls pass |
| Preserve constant register inputs in inline MC helpers; compile non-volatile CPUID and bind unindexed leaves 0/1 through the existing descriptor | Admission delta **pending the next WK full run**. All three remaining CPUID sites in `ZSTD_initDCtx_internal` are lifted (zero M2 majority-core owners); matched WK replay **0→1 compiled**. All 120 assembly rows, reports and emitted IR are unchanged | One query family: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; pure leaves 0/1 without ECX inputs, indexed queries, full register words and flags. 30 constraint and 13 file controls pass, including missing indexed inputs |
| Lower LOCK byte OR/AND/XOR inside a proved initialized, aligned integer field to a masked word atomic; bind promoted byte operands and separate MC LOCK prefixes | Admission delta **pending the next WK full run** (not in `191144`). Whole-image lowering removes **113 sites in 34 functions**, zero in M2 majority core. Matched WK replay **1→3 compiled**: `mp_config_acpi_legacy_irqs` and `kmem_cache_init` gain code generation. All 120 file rows and their emitted IR are unchanged. Unproved containing fields still require an opcode binding | One byte-mask family: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; every byte offset, immediate and promoted register masks, full words and neighboring fields. 29 constraint controls pass |
| Bind MOV memory sources with `re`/`er`: select a signed 32-bit immediate when it fits, otherwise retain the full register value | Whole-image delta **pending WK `191144`**, whose compiler includes the rule. Matched image lowering removes **27 sites in 25 functions** (zero in M2 majority core); this is not admission. All affected functions replayed through WK: **1→4 compiled** (`local_touch_nmi`, `arch_cpu_idle_enter`, `perf_sample_event_took` gain code generation). All 120 file rows and their emitted IR are unchanged | One MOV family: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; signed immediate boundaries, full 64-bit register values and neighboring GS scalar fields. 28 constraint controls pass |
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

MOV-constraint evidence: `results/p-gs-mc-20261008.tar.gz` (matched whole-image inventories, removed sites, controls and source snapshots), `results/p-gs-mc-all-20261008.tar.gz` (all 120 rows, CLI/pass agreement; emitted IR byte-identical to the SHA-rule overlay), `results/p-gs-mc-kvm-20261008.tar.gz` (family execution and canonical stock load). Existing all-body WK evidence therefore remains 27/29 compiled and seven admitted; no new whole-image admission is inferred.

Byte-mask evidence: `results/p-rmw-flags-20261008.tar.gz` (matched whole-image inventories, all 34 frozen WK compiler replays, controls, source snapshots and failures), `results/p-rmw-flags-all-20261008.tar.gz` (all 120 rows, CLI/pass agreement and byte-identical overlay), `results/p-narrow-bits-kvm-20261008.tar.gz` (one family: native canonical guest and eBPF U end-state guest; canonical stock admission).

CPUID evidence: `results/p-mc-next-20261008.tar.gz` (matched whole-image inventories, affected WK compiler replay, controls, frozen recipe and sources), `results/p-cpuid-all-20261008.tar.gz` (all 120 assembly rows; CLI/pass agreement and byte-identical report/IR; initial CLI run without prefetch descriptor bindings retained), `results/p-cpuid-kvm-20261008.tar.gz` (one query family: native canonical guest, eBPF U end-state guest and canonical stock admission). Leaf inputs follow [Intel SDM CPUID semantics](https://cdrdv2-public.intel.com/782156/325383-sdm-vol-2abcd.pdf).

Batch-entry evidence: `results/p-batch-bindings-20261008.tar.gz` (all 120 rows, report/IR agreement, comparison with the prior bound and unbound entries, eight controls and build logs), `results/p-batch-bindings-kvm-20261008.tar.gz` (one cache family, separate native/eBPF guests and canonical stock admission). This changes the standalone entry, not WK's existing pipeline; prior own-body measurements remain 27/29 compiled and seven admitted. Cache latency and persistence ordering are not tested.
