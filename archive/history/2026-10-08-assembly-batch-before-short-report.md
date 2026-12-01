# Assembly batch history through 2026-10-08

Historical workstream record. The current handoff is
[`experiments/p-asm-files/BATCH.md`](../../experiments/p-asm-files/BATCH.md).

# Assembly batch handoff

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode memory CMP/TEST operands and sign-extended immediates in the shared MC register/flags translator; retain read-only memory effects | Whole-image admission pending. Four image byte-test sites lower; matched WK replay **0→3/4 compiled** (`tasklet_unlock_wait`, `tasklet_kill`, `kbd_start`). `__x64_sys_ptrace` next fails other x86 assembly. All 120 file rows remain **28 lifted / 47 aliases / 45 unavailable**; IR identical to the stock-checked **25 compiled / seven admitted** artifact | One CMP/TEST family: **1,024** separate native/eBPF KVM pairs, **zero differences**, canonical stock load; 8/16/32/64-bit flags, register/immediate forms, sign extension and full surrounding bytes at an unaligned fixed offset. 27 constraint and 28 file controls pass |
| Recover runtime C prototypes from LLVM memory intrinsics and target library metadata; propagate through identical ELF extents and decoded tail jumps | +0 admitted; all 120 rows: **28 lifted / 47 aliases / 45 unavailable**. Six definitions newly compiled (`memmove`, `__memmove`, `memset`, `__memset`, `__pi_memset`, `memset_orig`); matched WK replay **19→25 compiled, seven admissions unchanged**. Next barrier: stock global-function pointer-return ABI; whole-image delta pending | Extended memory family: **1,024** separate native/eBPF KVM pairs, **zero differences**, canonical stock load; exact buffers and returns, lengths 0–768, overlap, byte offsets and backward REP MOVSQ at 704 bytes. Six batch and 26 constraint controls pass |
| Preserve existing DF facts across LLVM prefetch, vararg intrinsics and alias annotations | No new admission claim. Three CALL sites lower; matched configured-WK replay compiles `__dentry_path` and `prepend_path` (0→2). Canonical BTF leaves other assembly in both. All 120 file rows: 22 lifted / 47 aliases / 51 unavailable; WK 19 compiled / seven admitted, unchanged. Whole-image delta pending | Extended CALL family: 1,024 separate native/eBPF KVM pairs, zero differences; matching L1 stock load. 26 constraint controls and five batch controls pass |
| Resolve exact external JMP relocations against declared scalar C ABIs; retain caller-derived ABI propagation only for defined assembly entries | All 120 attempted: 22 lifted / 47 aliases / 51 unavailable; emitted IR unchanged. WK: 19 compiled / seven named admissions, zero gain; whole-image delta pending. Core task switch now reaches its incoming RSP/context requirement | Extended CALL family: 1,024 separate native/eBPF KVM pairs, zero differences; matching L1 stock admission. 13 file controls, 25 constraint controls and 200,000 host tail cases |
| Decode YMM shuffles, lane arithmetic and flag-preserving RORX; prove counted frame fills across exact loop exits, including nested loops | All 120 attempted: 22 lifted, 47 aliases, 51 unavailable. `sha256_transform_rorx` gains IR and next hits the BPF stack limit. WK replay: 19 compiled / seven named admissions, zero gain; whole-image delta pending | One AVX2 family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock admission. Lane boundaries, mask zeroing, saturated shifts, unaligned sources, flags and counted fills; 35 host controls plus 25 constraint controls |
| Prove indexed private-frame bounds and initialized bytes; retain SUB/CMP signed predicates; decode scalar byte swaps and SIMD byte shifts | All 120 attempted: 21 lifted, 47 aliases, 52 unavailable; current WK emitted-body replay: 19 compiled, seven named admissions. No additional body emitted; whole-image delta pending. SHA-NI next fails a frame bound; AVX2 next fails VPSHUFBYrr | One frame family: 1,024 separate native/eBPF KVM pairs, zero differences; indexed bytes, overlapping stores, swaps, SIMD transfer/shift and signed conditions; canonical stock load succeeds; 24 frame and 25 constraint controls |
| Bind unlocked XADD/CMPXCHG addresses through existing per-opcode effects without an alignment promise | All 120 rows unchanged: 21 lifted / 47 C-alias obligations / 52 unavailable. WK inline-family replay: 12 more emitted, zero admitted; full-image delta pending | One local-exchange family: 1,024 separate native/eBPF KVM pairs, zero differences; packed words, old results and zero flags; matching stock admission succeeds |
| Use existing local XADD effects for unlocked memory arithmetic in the MC inline lifter | 0 measured admission gain; all 120 rows unchanged: 21 lifted / 47 C-alias obligations / 52 unavailable; file IR unchanged | One local-arithmetic family: 1,024 separate native/eBPF KVM pairs, zero differences; packed global words and sign/zero outputs; matching stock admission succeeds |
| Retain x86 DF through existing local KOperation lowering before file/inline CALL binding | Pending next WK full run; all 120 rows remain 21 lifted / 47 C-alias obligations / 52 unavailable; file IR unchanged | Extended CALL family: 1,024 separate native/eBPF KVM pairs, zero differences; matching L1 stock admission succeeds |
| Bind LLVM indirect scalar outputs through legal register allocation in the shared inline MC path | All 120 rows attempted; 21 lifted, 47 aliases, 52 unavailable; file IR unchanged (19 compiled / seven admitted). Whole-image admission pending | Extended ADD/SUB family: 1,024 separate native/eBPF KVM pairs, zero differences; scalar outputs, flags and packed destinations; canonical stock load succeeds |
| Bind cache-maintenance MC addresses to existing per-opcode descriptors and retain typed pointer arithmetic | All 120 rows attempted; 21 lifted, 47 aliases, 52 unavailable; file IR matches the WK artifact (19 compiled / seven admitted). Whole-image admission pending | One CLFLUSH/CLFLUSHOPT/CLWB family: 1,024 separate native/eBPF KVM pairs, zero differences; registers, flags and memory contents; matching stock load succeeds |
| Bind declared scalar C CALL arguments/results and preserve proved DF summaries through typed helper calls | All 120 rows attempted; 21 lifted, 47 aliases, 52 unavailable; WK 19 compiled / seven admitted. Whole-image delta pending; eight additional inline CALL sites lowered | One extended CALL family: 1,024 separate native/eBPF KVM pairs, zero differences; scalar results, pointer arguments, saved registers and memory effects; matching L1 stock load succeeds |
| Whole-inventory MC decoding, tail prototypes and identical ELF-extent ABI propagation | All 120 rows attempted; 11→14 IR bodies initially; two empty exports admitted individually by WK | Copy family: 1,024 separate native/eBPF KVM pairs, zero differences; full buffers, guards and returns |
| Retain declared C types and emit debug records for decoded extents | +1: `__static_call_return`; SSSE3 Blake progresses from missing BTF type to nullable-pointer rejection | Instruction IR unchanged; existing copy-family differential retained |
| Decode original caller bytes around alternatives; project register results proven identical to inputs at every return | +2: `__sw_hweight32`, `__sw_hweight64`; 14→16 IR bodies | Register/arithmetic family: 1,024 separate native/eBPF KVM pairs, zero differences; source alternatives remain in callers |
| Recover bounded private frames; scalar memory arithmetic, rotates/double shifts, aligned vector stores and SSE/VEX qword shifts | +0 admitted; `sha256_transform_avx` gains an IR body and BPF code (16→17 lifted); next failure is nullable-pointer access | Existing SHA family: 1,024 separate native/eBPF KVM pairs and independent SHA calculations, zero differences; original lifted AVX body retained |
| Prove SIMD table-induction alignment with LLVM ScalarEvolution | +0 admitted; `sha256_transform_ssse3` gains an IR body and BPF code (17→18 lifted); next failure is nullable-pointer access | Existing SHA family with SSSE3: 1,024 separate native/eBPF KVM pairs and independent SHA calculations, zero differences |
| Prove narrow-register upper halves from original MC callers and project register results constant at every return | 18→19 lifted (`__clear_pages_unrolled`); admission increase awaits WK | Four host batch tests pass; page-family KVM attempt interrupted before execution, no differential claim |
| Rerun every emitted body with current WK lowering and its KVM stock loader | 17/19 compiled, 7/19 admitted individually; shared compiler changes included, whole-image delta pending | Existing family differentials retained; stock admission only in this run |
| Prove caller DF state through decoded instructions and source C calls; bind only proved sites; project balanced stack-register results and unused arguments | +0 measured admission; 19→21 lifted, 17→19 compiled; 1,604 inline CALL sites bound. The two new bodies need compiled C callees in WK's next full run | CALL/save/restore and fixed-stack constraints: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Add ADC/SBB and carry-flag instructions to the shared MC translator; rerun all 120 extents and every emitted body through rebuilt WK tools | +0 file-body admissions: 21 lifted, 47 aliases, 52 unavailable; 19/21 compiled, 7/21 admitted | Carry family: 1,024 separate native/eBPF KVM pairs, zero differences; 8/16/32/64-bit results and flags; canonical stock load succeeds |
| Share implicit-register KOperation emission between file and inline MC translation; resolve image descriptors before WK's file pass | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; rebuilt WK compiles 19/21 and admits 7/21 | Query family: 1,024 separate native/eBPF KVM pairs, zero differences; decoded CPUID body and inline queries; timestamp ABI checks exclude time values |
| Share register-result projection with inline MC bodies and recognize closed aggregate stack identities | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; rebuilt WK compiles 19/21 and admits 7/21 | POPCNT with fixed stack and flag constraints: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Bind asm-goto successors through the shared MC control-flow translator and configured Linux alternatives | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; rebuilt WK compiles 19/21 and admits 7/21 | TEST/BT/JCC family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Translate scalar MOV stores in the shared MC register/flags translator, preserving volatile inline accesses | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; file IR unchanged; rebuilt WK compiles 19/21 and admits 7/21 | MOV-store family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Close projected stack identities through SSA merges; retain unbound or changed execution stacks | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; file IR unchanged; rebuilt WK compiles 19/21 and admits 7/21 | Branching POPCNT/MOV with fixed-stack constraints: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Share MC string-transfer semantics with inline callers; preserve typed pointer advancement and volatile accesses | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; rebuilt WK compiles 19/21 and admits 7/21 | MOVS/STOS family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Preserve caller DF across MC-decoded branches and asm-goto successors | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; emitted IR byte-identical to the stock-checked 19 compiled / seven admitted artifact | TEST/BT/JCC followed by REP MOVSB: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Share LFENCE KOperation emission with inline MC translation | +0 file-body admissions: all 120 extents attempted; 21 lifted, 47 aliases, 52 unavailable; emitted IR unchanged | Inline and decoded-file LFENCE: 1,024 separate native/eBPF KVM pairs, zero differences; matching L1 stock load succeeds; registers/flags and timestamp widths, no timing proof |

Current complete assembly batch: **28 lifted, 47 weak C-body alias obligations,
45 unavailable**. Matched WK compiler/stock-loader replay: **25/28 compiled**,
**7/28 named admissions**. Eleven pointer-return bodies and two incomplete BTF
prototypes stop before their own-body checks; three bodies fail nullable-pointer
access, three exceed the BPF stack limit, and two need compiled C callees.
Whole-image admission and closure-complete deltas await WK's full run.
`__SCT__*` remains SC's workstream.

Remaining lift failures: exception recovery 24; caller state/ABI 10; indexed
computational body 1; bootstrap stack context 1; typed data relocation 5;
call ABI 2; external branch 1; opcode 1.
Core: `copy_mc_enhanced_fast_string` requires machine-check recovery (type 14);
`__switch_to_asm` requires P7/P8 task-context bindings. SHA-NI still needs a proved index bound; AVX2 now emits IR and reaches the BPF stack limit.

Native oracle and stock admission: canonical Linux 7.1.8 `#10`. Differential
eBPF execution: Linux 7.1.8-00269-gb809cfaaf37b-dirty `#63`; differential guests
have four CPUs. SSSE3 SHA-family admission processed 11,529 instructions at the
unchanged 1M limit, states 4/9/9. Host diagnostics: three batch tests, twelve MC
tests, twelve frame/opcode controls and two SHA tests; unknown frame bytes,
escaping addresses and unaligned induction starts/strides are rejected.

Raw latest: `results/p-asm-induction-alignment-20261007.tar.gz` (18-body IR,
CLI/pass agreement, host diagnostics), `results/p-asm-induction-admission-20261008.tar.gz`
(all 18 WK results), `results/p-asm-induction-kvm-20261008.tar.gz` (SHA differential).
Tool failures retained in `results/p-asm-induction-stale-tools-20261008.tar.gz`
(cached build lacks arg-packet pass) and `results/p-asm-induction-preparation-build-20261008.tar.gz`
(concurrent SC preparation build errors); the overlay uses rebuilt WK lowering stages.
Frame evidence: `results/p-asm-private-frames-20261007.tar.gz`,
`results/p-asm-private-frames-admission-20261007.tar.gz`,
`results/p-asm-private-frame-kvm-20261007.tar.gz`.
Previous: `results/p-asm-projection-batch-20261007.tar.gz`,
`results/p-asm-projection-admission-20261007.tar.gz`,
`results/p-asm-register-family-20261007.tar.gz`.
Before result projection: `results/p-asm-register-batch-20261007.tar.gz` and
`results/p-asm-register-admission-20261007.tar.gz` (aggregate-return failures).
Earlier evidence: `results/p-asm-copy-family-20261007.tar.gz`,
`results/p-asm-types-batch-20261007.tar.gz`, `results/p-asm-types-admission-20261007.tar.gz`,
`results/p-asm-abi-batch-20261007.tar.gz`, `results/p-asm-wk-admission-20261007.tar.gz`
and `results/p-asm-batch-20261007.tar.gz`.

WK invokes `ebpfos-asm-file-batch` on its original module before extraction.
Rerun all bodies: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
Canonical IR/BTF/images are referenced; only small assembly IR and logs are archived.

Latest caller-state evidence: `results/p-asm-caller-final-20261008.tar.gz`
(all 120 rows, CLI/pass agreement, four host tests),
`results/p-asm-caller-admission-20261008.tar.gz` (before constant projection),
`results/p-asm-caller-kvm-20261008.tar.gz` (interrupted preparation).
Inline assembly failures in WK now take priority over remaining file bodies.
Current complete WK verification: `results/p-asm-wk-current-20261008.tar.gz`
(`summary.json`, `per-function.jsonl.gz`, raw compiler and KVM verifier logs).
Fresh all-120 CLI/pass run: `results/p-asm-bits-all-20261008.tar.gz`;
its assembly IR is byte-identical to the caller-state batch verified above.

Current CALL-family evidence: `results/p-asm-calls-projection-20261008.tar.gz`
(all 120 rows and exact CLI/pass agreement), `results/p-asm-calls-wk-final-20261008.tar.gz`
(all 21 WK results), `results/p-asm-call-constraints-kvm-20261008.tar.gz`
(representative differential), `results/p-inline-calls-20261008.tar.gz`
(whole-module inventory, five batch tests and 43 DF controls). The decoded
`preempt_schedule_thunk` and `preempt_schedule_notrace_thunk` bodies call their
original C callees; 132 sites without proved DF remain unavailable.

Current carry rerun: `results/p-asm-carry-all-20261008.tar.gz` (all 120 rows and CLI/pass agreement), `results/p-asm-carry-wk-20261008.tar.gz` (raw compiler/KVM logs), `results/p-asm-carry-wk-names-20261008.tar.gz` (WK's encoded-BTF-name attribution replay), `results/p-inline-carry-widths-kvm-20261008.tar.gz` (differential).

Current query rerun: `results/p-asm-queries-final-20261008.tar.gz` (all 120 rows and CLI/pass agreement), `results/p-asm-queries-wk-20261008.tar.gz` (rebuilt compiler and stock KVM logs), `results/p-inline-queries-final-kvm-20261008.tar.gz` (representative family). The execution object is compiled from the same fixture against the execution guest's BTF; the canonical object remains the stock admission artifact.

Current register-projection rerun: `results/p-asm-stack-final-20261008.tar.gz` (all 120 rows and CLI/pass agreement), `results/p-asm-stack-wk-20261008.tar.gz` (rebuilt WK tools and stock KVM logs), `results/p-inline-next-20261008.tar.gz` (matched whole-image diagnostics and host controls), `results/p-inline-stack-population-final-kvm-20261008.tar.gz` (family differential). The final file IR is identical to the overlay used in the stock run.

Current asm-goto rerun: `results/p-asm-branches-all-20261008.tar.gz` (all 120 rows and CLI/pass agreement), `results/p-asm-branches-wk-20261008.tar.gz` (rebuilt WK stock logs), `results/p-inline-branches-20261008.tar.gz` (matched image diagnostics), `results/p-inline-branches-kvm-20261008.tar.gz` (family differential).

MOV-store raw: `results/p-asm-memory-all-20261008.tar.gz` (CLI and pass agree on all 120 extents), `results/p-asm-memory-wk-20261008.tar.gz` (rebuilt WK stock checks), `results/p-inline-core-20261008.tar.gz` (whole-image comparison and controls), `results/p-inline-memory-kvm-20261008.tar.gz` (family differential).

SSA-merge raw: `results/p-asm-register-merges-all-20261008.tar.gz` (all 120 extents), `results/p-asm-register-merges-wk-20261008.tar.gz` (rebuilt WK stock checks), `results/p-inline-register-merges-20261008.tar.gz` (whole-image comparison and controls), `results/p-inline-register-merges-final-kvm-20261008.tar.gz` (family differential).

String-transfer raw: `results/p-asm-string-mc-final-all-20261008.tar.gz` (all 120 extents and CLI/pass agreement), `results/p-asm-string-mc-wk-20261008.tar.gz` (rebuilt WK stock checks), `results/p-inline-string-mc-20261008.tar.gz` (whole-image comparison), `results/p-inline-string-mc-complete-kvm-20261008.tar.gz` (family differential). Initial null stack-result assertion retained in `results/p-asm-string-mc-all-20261008.tar.gz`.

Branch/DF raw: `results/p-asm-branch-df-all-20261008.tar.gz` (all extents and CLI/pass agreement), `results/p-inline-loads-20261008.tar.gz` (whole-image comparison, 64 additional CALL sites bound across 37 callers (five in the common core)), `results/p-inline-branch-df-final-kvm-20261008.tar.gz` (differential). The all-body IR is byte-identical to `results/p-asm-string-mc-final-all-20261008.tar.gz`, verified in `results/p-asm-string-mc-wk-20261008.tar.gz`; no repeated admission claim.

LFENCE raw: `results/p-asm-lfence-all-20261008.tar.gz`, `results/p-inline-lfence-frozen-kvm-20261008.tar.gz`. Emitted IR retains SHA-256 `56a330c1a7312e5cd397dd645ea3402cbb3490c64c6b3ea8a7b1e2b617caa09a`; the previously stock-checked file result remains 19 compiled / seven admitted. Whole-image admission is pending `results/wk-20261008T070628Z` on `.build/p-lfence-kernel` (L1 `8350f70f4`).

Scalar CALL raw: `results/p-asm-call-abi-all-20261008.tar.gz` (all rows and CLI/pass agreement), `results/p-asm-call-abi-wk-20261008.tar.gz` (all emitted bodies through WK's saved compiler recipe and matching L1 stock loader), `results/p-call-abi-bound-kvm-20261008.tar.gz` (family differential). Assembly IR SHA-256 `cc979d489d3d92dd51a16a628f5736b357e9429a17cc6129bb52ad5736296e3c`; the seven admissions remain unchanged. Whole-image `070628` has completed compilation (14,293 original / 233 auxiliary bodies compiled) and is loading; it predates this CALL rule.

Cache raw: `results/p-asm-cache-all-20261008.tar.gz`, `results/p-cache-mc-final-kvm-20261008.tar.gz`, `results/p-cache-mc-20261008.tar.gz`. Assembly IR retains SHA-256 `cc979d489d3d92dd51a16a628f5736b357e9429a17cc6129bb52ad5736296e3c`; its WK result remains 19 compiled / seven admitted. The remaining file barriers are unchanged.

DF-transfer raw: `results/p-proof-df-20261008.tar.gz` (all rows, CLI/pass agreement, file-IR comparison and matched whole-source runs), `results/p-proof-df-final-kvm-20261008.tar.gz` (one CALL-family differential). File IR comparison differs only in LLVM’s module identifier; no new file-body admission is claimed.

Local-arithmetic raw: `results/p-local-arithmetic-20261008.tar.gz` (all rows and CLI/pass agreement), `results/p-local-arithmetic-global-kvm-20261008.tar.gz` (family differential). Whole-image acceptance awaits WK’s next completed run.

Local-exchange raw: `results/p-local-exchanges-20261008.tar.gz` (all rows and CLI/pass agreement, affected-family WK compilation and leaf loads), `results/p-local-exchanges-kvm-20261008.tar.gz` (family differential). File IR is unchanged.

Frame-rule raw: `results/p-indexed-frames-20261008.tar.gz` (all-120 CLI/pass agreement and host controls), `results/p-indexed-frames-wk-20261008.tar.gz` (all 21 WK compiler/load results), `results/p-indexed-frames-comparison-final-kvm-20261008.tar.gz` (differential). The main archive retains earlier family attempts: runner layout mismatch, canonical test-run unavailable (-524), and unsupported OR64mr in the initial fixture. No assumed frame bounds or initialized bytes are added.

AVX2 raw: `results/p-avx2-mc-20261008.tar.gz` (all-120 CLI/pass agreement, host controls and earlier failures), `results/p-avx2-mc-nested-wk-20261008.tar.gz` (all 22 through WK’s saved compiler and canonical stock loader), `results/p-avx2-mc-program16-kvm-20261008.tar.gz` (family differential). The closed family test retains two computational subprograms checked in the driver’s context; it does not establish standalone SHA admission. Core file bodies still require source exception recovery or P7/P8 execution contexts.

Tail-transfer raw: `results/p-tail-mc-20261008.tar.gz` (all-120 CLI/pass agreement, unchanged emitted IR, controls and failed earlier attempts), `results/p-tail-wk-20261008.tar.gz` (all emitted bodies through WK’s saved compiler/stock loader), `results/p-tail-calls-kvm-20261008.tar.gz` (CALL-family differential). No task-stack binding is invented; that remains P7/P8.

Intrinsic DF evidence: `results/p-df-memory-20261008.tar.gz` (matched canonical and configured-image inventories, both affected callers through WK’s saved compiler, controls and discarded zero-gain experiments), `results/p-df-memory-calls-kvm-20261008.tar.gz` (family differential), `results/p-df-memory-all-20261008.tar.gz` (all 120 rows), `results/p-df-memory-file-wk-20261008.tar.gz` (all emitted bodies with stock logs). Fault recovery and typed per-CPU state remain the core prerequisites.

Memory-prototype evidence: `results/p-memory-prototypes-all-20261008.tar.gz`
(all 120 rows, CLI/pass agreement), `results/p-asm-next-all-20261008.tar.gz`
(matched baseline), `results/p-memory-prototypes-wk-20261008.tar.gz` and
`results/p-memory-prototypes-wk-baseline-20261008.tar.gz` (paired WK compiler
and canonical stock-loader results), `results/p-memory-prototypes-kvm-20261008.tar.gz`
(memory-family differential), `results/p-memory-prototypes-work-20261008.tar.gz`
(controls, comparison, source snapshots and failed earlier test attempts).
Variable-length backward REP still rejects on pointer/count correlation; the
704-byte case passes. Private-buffer tests establish neither global pointer-return
admission nor the original callers' memory contexts.

Memory-comparison evidence: `results/p-memory-compare-20261008.tar.gz`
(matched whole-image inventories, all four affected WK compiler replays and
host controls), `results/p-memory-compare-all-20261008.tar.gz` (all 120 rows,
CLI/pass agreement; assembly IR SHA-256
`0ff0c03320f1320b321c2f7713cf00aaf3dd5cc0f89003119f80cea94bb7a7a5`,
identical to the memory-prototype batch), `results/p-memory-compare-kvm-20261008.tar.gz`
(family differential). Earlier variable-address fixture rejection remains in
`results/p-memory-compare-kvm-variable-address-20261008.tar.gz`; fixed-offset
KVM cases do not establish arbitrary variable-address admission.
