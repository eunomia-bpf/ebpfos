# Inline assembly batch

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind fixed registers, ties, multiple scalar results and all 16 x86 flag conditions; share the file-assembly MC register/flags translator | Pending next WK full run; whole-module unhandled sites 21,428→21,041, functions containing nonempty asm 6,256→6,234 | 1,024 separate native/eBPF KVM pairs, zero differences; ADD/SUB results and all condition outputs; canonical stock load succeeds |
| Parse Linux SMP lock-site records in MC; expand immediate/address modifiers and assembler macro escapes | Pending next WK full run; current shared compiler unhandled sites 21,041→17,775, functions containing nonempty asm 6,234→5,848 (includes U lock-effect code) | CMPXCHG/XADD: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Select configured Linux alternatives through ELF records; translate POPCNT and register BT/BTS/BTR/BTC with defined flags; honor immediate constraint ranges | Pending next WK full run; unhandled sites 17,775→17,555, functions containing nonempty asm 5,848→5,790; all 138 remaining POPCNT sites lowered | Each family: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock loads succeed |
| Bind decoded register-saving CALL bodies using per-site DF proofs; remove proved stack-register identities | Pending next WK full run; 1,604 sites bound, unhandled sites 17,555→15,951; functions containing nonempty asm remain 5,790 | CALL/save/restore and fixed-stack constraints: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Decode aligned LOCK BTS/BTR/BTC and carry outputs through MC; use U's single atomic old/new-word effect | 0 measured admission; matched full-module unhandled sites remain 15,327 (older table rules already cover the image's supported bit updates) | 1,024 separate native/eBPF KVM pairs, zero differences; 32/64-bit signed word extents, immediate wrapping, CF/NC; canonical stock load succeeds |
| Translate ordinary scalar memory reads and ADC/SBB carry chains, including CLC/STC/CMC; retain volatile reads and compiler memory clobbers | Pending WK full run; matched unhandled sites 15,327→15,291; functions containing nonempty asm 5,790→5,766; all 22 remaining ADC instructions lowered | 1,024 separate native/eBPF KVM pairs, zero differences; 8/16/32/64-bit carry, borrow and six flag outputs; canonical stock load succeeds |
| Bind implicit-register MC queries to existing per-opcode KOperations; select ordered timestamp alternatives; resolve descriptors before file lifting in WK | Pending WK full run; 31 ordered timestamp sites bound; matched unhandled sites 15,287→15,256; 22 functions leave native asm, including `ktime_get`, `read_tsc`, `trace_clock_x86_tsc` | 1,024 separate native/eBPF KVM pairs, zero differences; inline and decoded-file CPUID words/flags; timestamp upper halves/flags, not independent clock values; canonical stock load succeeds |
| Project MC-proved register identities and constants in inline helpers; remove only closed RSP read/write pairs, including aggregate results and flag assumptions | Pending WK full run; 134 pairs removed, 78 image functions leave named-register intrinsics, including 63/65 of WK's recorded named-register failures; native-asm sites unchanged | POPCNT with a fixed stack constraint and flag outputs: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Bind asm-goto labels to LLVM successors; decode configured alternatives and TEST/BT/JCC control flow; preserve PHIs and duplicate edges | Pending WK full run; 571 sites lowered, unhandled sites 15,256→14,685; 124 functions leave native asm, including ten common-core functions | 1,024 separate native/eBPF KVM pairs, zero differences; 32/64-bit TEST/BT branches with three exits and fallthrough; canonical stock load succeeds |
| Translate ordinary scalar MOV stores in multi-instruction MC statements; preserve volatile accesses, compiler clobbers and flags | Pending WK full run; five sites lowered, unhandled sites 14,685→14,680; four previously uncompiled functions leave native asm, including two common-core IPI functions | 1,024 separate native/eBPF KVM pairs, zero differences; 8/16/32/64-bit register and immediate stores, readback and preserved flags; canonical stock load succeeds |
| Follow MC-projected stack identities through aggregate PHIs/selects; require closed uses and stack-preserving paths from every read | Pending WK full run; `cpu_map_shared_cache` and `intel_pmu_check_event_constraints_all` lose the last two named-register failures in WK's compilation checkpoint; reads 723→719, writes 649→647; native-asm sites unchanged | Branching POPCNT/MOV with a shared fixed-stack constraint: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |
| Bind source DF facts to the shared MC MOVS/STOS translator; retain volatile transfers and typed pointer advancement | Pending WK full run; seven sites lowered, unhandled sites 14,680→14,673; `memcpy_fromio`, `memcpy_toio`, `text_poke_memcpy` leave native asm | 1,024 separate native/eBPF KVM pairs, zero differences; 8/16/32/64-bit MOVS/STOS, REP/tails, full buffers/guards, pointer advancement, count and flags; canonical stock load succeeds |

| Preserve source DF across MC-decoded local branches and bound asm-goto successors; retain exception recovery and unknown transfers | Pending WK full run; 64 additional CALL sites bound across 37 callers (five in the common core); named-register reads 719→683 and writes 647→611; native-asm owners unchanged | TEST/BT/JCC followed by REP MOVSB: 1,024 separate native/eBPF KVM pairs, zero differences; canonical stock load succeeds |

MC inventory: 32,837 source sites, 32,095 decoded, including empty barriers.
Largest families by sites: MOV 6,040; INC 2,853; CMPXCHG 2,836;
DEC 2,547; CALL 2,362; BT 791; XADD 788. These include source alternatives.
Initial inventory failures: 688 control-flow labels, 46 MC parse failures,
eight indirect-register constraints. Current remaining inventory binds label
operands and retains 32 MC parse failures and eight indirect-register constraints;
exception recovery and mutable jump-label keys remain unavailable.

Effect semantics remain U's area; indirect BPF calls remain SC's. The new
computation path retains unsupported effects and rejects live unbound state.
WK invokes `p-x86-lower` for every unit and supplies the configured CPU feature
table to both inline and file assembly. Unsupported effects and live undefined
flags remain explicit failures.

Raw: `results/p-inline-batch-20261008.tar.gz` (`inventory.json`,
`whole-module-report.log`, `remaining-report.json`, constraint controls),
`results/p-inline-family-final-20261008.tar.gz` (KVM cases and verifier logs).
Two host tests cover 448 width/condition combinations and five rejection
controls. Oracle/stock admission: canonical Linux 7.1.8 #10; eBPF execution:
Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. Whole-image headline remains WK's.

Latest raw: `results/p-inline-metadata-20261008.tar.gz` (all sites,
whole-module verification, three constraint/section tests and U effect controls),
`results/p-inline-atomic-kvm-20261008.tar.gz` (atomic-family KVM cases).
Exception tables, alternatives, executable data and wrong-sized SMP records
remain rejected by the single-operation handlers.

Current raw: `results/p-inline-bits-20261008.tar.gz` (whole-module logs,
inventories, six host controls and native MC immediate selection),
`results/p-inline-bit-test-kvm-20261008.tar.gz`,
`results/p-inline-population-kvm-20261008.tar.gz` (family cases and verifier logs).

CALL-family raw: `results/p-inline-calls-20261008.tar.gz` (full-module
inventory, 43 DF controls and five batch tests),
`results/p-asm-call-constraints-kvm-20261008.tar.gz` (KVM differential).
The all-120 assembly batch now emits 21 bodies; WK compiles 19 and admits
seven in its assembly-only run. The two new thunks need their compiled C
callees for stock checking; 132 unproved caller sites remain unavailable.

LOCK-bit raw: `results/p-inline-locked-bits-20261008.tar.gz` (matched whole-module runs and seven host tests), `results/p-inline-locked-bits-kvm-20261008.tar.gz` (differential). Earlier test failures are retained in `results/p-inline-locked-bits-kvm-first-20261008.tar.gz` (standalone MC LOCK prefix), `results/p-inline-locked-bits-kvm-index-20261008.tar.gz` (unsigned test index), and `results/p-inline-locked-bits-kvm-offset-20261008.tar.gz` (stock signed variable-offset rejection). The final family test selects each signed word extent explicitly; it does not prove arbitrary variable-offset admission.

Carry raw: `results/p-inline-carry-20261008.tar.gz` (matched whole-module runs, ten host tests, distinct inline literal storage and rejected unbound CF/segmented accesses/stores), `results/p-inline-carry-widths-kvm-20261008.tar.gz` (final differential), `results/p-inline-carry-kvm-20261008.tar.gz` (earlier 32/64-bit differential). All-120 file batch: `results/p-asm-carry-all-20261008.tar.gz`; rebuilt WK tools compile 19/21 and admit 7/21, unchanged. Raw stock logs: `results/p-asm-carry-wk-20261008.tar.gz`; encoded BTF name attribution replay: `results/p-asm-carry-wk-names-20261008.tar.gz`.

Query raw: `results/p-inline-queries-20261008.tar.gz` (matched compiler snapshots, whole-module runs, WK preparation order, 11 host tests); `results/p-inline-queries-final-kvm-20261008.tar.gz` (family differential, canonical admission and separately compiled execution-image descriptors); `results/p-asm-queries-final-20261008.tar.gz`, `results/p-asm-queries-wk-20261008.tar.gz` (all 120 extents and all 21 stock checks). Both matched inventories exclude compiler-emitted proof calls, counted separately: 556→587; native-asm owners 5,609→5,587. Earlier raw: `results/p-inline-queries-kvm-20261008.tar.gz` (BTF ID mismatch), `results/p-inline-queries-stock-kvm-20261008.tar.gz` (stock load succeeds, test-run returns -524), `results/p-inline-queries-bound-kvm-20261008.tar.gz` (inline-only differential). Missing descriptors and configured LFENCE alternatives remain unavailable.

Register-projection raw: `results/p-inline-next-20261008.tar.gz` (matched snapshots, whole-image diagnostics, 12 host tests and five batch controls), `results/p-inline-stack-population-final-kvm-20261008.tar.gz` (family differential), `results/p-asm-stack-final-20261008.tar.gz`, `results/p-asm-stack-wk-20261008.tar.gz` (all 120 extents and all 21 stock checks). That run retained two named-register failures with stack results merged through PHIs. Initial failures remain raw: `results/p-inline-stack-population-kvm-20261008.tar.gz` and diagnostic logs in the register-projection archive. Live stack addresses, changed RSP values and intervening calls remain unsupported. In that run `native_sched_clock` needed typed indexed per-CPU reads from U's lowering.

Asm-goto raw: `results/p-inline-branches-20261008.tar.gz` (matched whole-image snapshots, 14 host tests, five batch controls), `results/p-inline-branches-kvm-20261008.tar.gz` (family differential), `results/p-asm-branches-all-20261008.tar.gz`, `results/p-asm-branches-wk-20261008.tar.gz` (all 120 extents and rebuilt WK stock checks). Missing feature tables, unbound flags, explicit returns, exception recovery and asm-goto register outputs remain unsupported.

MOV-store raw: `results/p-inline-core-20261008.tar.gz` (matched whole-image runs, 15 host tests, five batch controls and core failure diagnostics), `results/p-inline-memory-kvm-20261008.tar.gz` (family differential), `results/p-asm-memory-all-20261008.tar.gz`, `results/p-asm-memory-wk-20261008.tar.gz` (all 120 extents and rebuilt WK stock checks). The four functions are `__default_send_IPI_dest_field`, `__default_send_IPI_shortcut`, `native_apic_mem_eoi`, and `native_apic_mem_write`; their device addresses still need typed MMIO effects. Core prerequisites remain exception-table zero-padding recovery for `sized_strscpy`, typed per-CPU monitoring plus MONITORX/MWAITX for `delay_halt_mwaitx`, and TPAUSE for `delay_halt_tpause`. An empty tied-output experiment was discarded: it removed no native-assembly barrier and its old BPF code generation already succeeded.

SSA-merge raw: `results/p-inline-register-merges-20261008.tar.gz` (matched whole-image runs, 17 host controls, five batch controls; final family IR byte-identical to the executed artifact), `results/p-inline-register-merges-final-kvm-20261008.tar.gz` (differential), `results/p-asm-register-merges-all-20261008.tar.gz`, `results/p-asm-register-merges-wk-20261008.tar.gz` (all 120 extents and rebuilt WK stock checks). Unbound or changed execution stacks, escaping addresses, cyclic transport and intervening calls remain unsupported. The earlier unsupported-NOT fixture is retained in `results/p-inline-register-merges-kvm-20261008.tar.gz`.

String-transfer raw: `results/p-inline-string-mc-20261008.tar.gz` (matched image runs, 18 host and five batch controls), `results/p-inline-string-mc-complete-kvm-20261008.tar.gz` (family differential), `results/p-asm-string-mc-final-all-20261008.tar.gz`, `results/p-asm-string-mc-wk-20261008.tar.gz` (all 120 extents and rebuilt WK stock checks). Unknown/set DF and exception recovery remain unavailable. Initial pointer-OR stock rejection: `results/p-inline-string-mc-kvm-20261008.tar.gz`; initial null stack-result assertion: `results/p-asm-string-mc-all-20261008.tar.gz`. Final family IR matches the executed artifact.

Branch/DF raw: `results/p-inline-loads-20261008.tar.gz` (matched whole-image runs, 19 host controls, five batch controls; the first mixed-plugin crash is retained), `results/p-inline-branch-df-final-kvm-20261008.tar.gz` (differential), `results/p-asm-branch-df-all-20261008.tar.gz` (all 120 extents and CLI/pass agreement). File IR SHA-256 `56a330c1a7312e5cd397dd645ea3402cbb3490c64c6b3ea8a7b1e2b617caa09a` matches the artifact in `results/p-asm-string-mc-wk-20261008.tar.gz`: 19/21 compiled, 7/21 admitted. Remaining core prerequisites include exception recovery in `sized_strscpy` and unresolved per-CPU storage in `_prb_read_valid`; pointer-valued slots retain U/V’s storage and provenance obligations. WK’s active `055751` started before this rule; its successor must measure the admission delta.
