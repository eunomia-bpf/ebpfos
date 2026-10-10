# Assembly batch

WK alone runs the full image. Completed `wk-20261009T212020Z`:
**13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**.
Active `wk-20261010T001808Z`: **13,851 compiled**, admission pending.
Its 58 GS losses include eight previously admitted/five closed bodies.
Scoped replay restores retired CPU arrays, contrary to the design; U owns routing.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Use the lifter's MC/constraint checks to name missing memory KOperation bindings; rank the first emitted assembly failure | **0; semantics unchanged.** Four core bodies already compile on matching L1: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`. Pointer-valued exchanges in `wake_q_add`/`mark_oom_victim` need V's storage/alignment facts. Read-only WK log reclassification corrects 238 owners, including `copy_from_kernel_nofault` → U | Ten host memory-family controls and 48 report tests pass. Four paired objects byte-identical; stock KVM: two nullable-pointer rejections, one unresolved IRQ binding, one entry complexity failure (not an own-body verdict). No new instruction semantics or execution claim |
| MC unlocked BTS/BTR64 returns CF and inverted CF, including nonvolatile memory-clobber sites | **0 scoped admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray next rejects a nullable parameter read at instruction 10 (V); the others stop before body verification at recursion and unresolved `strlen`. WK gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; signed indices, immediate wrapping, aligned/unaligned words and neighboring bytes. Stock out-of-bounds control rejects; six bit tests and real-BTF binding controls pass |
| Initialized, padding-free global byte/short arrays supply the containing word for MC LOCK AND/OR/XOR8 | **3 scoped original bodies:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 loads stop at unresolved callees; two still need a pointer span. WK full-run gain pending | **1,024 separate native/eBPF KVM pairs, zero differences**; SF/ZF, all array bytes and surrounding guards; seven host controls pass |
| Route missing typed CPU/storage contracts to U; retain other MC/recovery failures with P | **0.** All eight prior admissions remain blocked. Eleven original-function checks distinguish retired preparation from current GS requirements; 44 report tests pass | No instruction semantics changed; no new differential execution |
| Existing MOV64 exception lowering, tested on the highest core hub | **0.** `sized_strscpy` compiles with existing L1 `fa4111f7e`; stock KVM rejects its named body at instruction 21: arithmetic on `mem_or_null` (V) | Load only; no execution claim |

**Evidence/open:** [bitword](../../results/p-bitword-20261010.tar.gz): selected
original units, paired outputs, raw stock loads and array differential.
Final compiler output byte-identical to executed family object; sequential
comparison, not concurrency proof.
[Regression routing](../../results/p-regression-routing-20261010.tar.gz): selected
source units, CPU-array replay, compiler identities, matching-L1 comparison,
raw KVM load. Canonical BTF lacks `fault_mov64` (25 bindings); matching L1
supplies it (59). WK must explicitly select matching image/BTF to measure
existing lowerings; canonical headline unchanged.
The [six-core check](../../results/p-core-rmw-20261010.tar.gz) retains paired
compiler outputs, raw KVM loads and read-only diagnostic reclassification.
WK alone can measure whole-image admission with matching L1; its next run
must compile against that image's BTF with
`--kernel-build .build/p-local-carry-kernel-20261010`; canonical objects have
different numeric descriptor IDs and cannot be replayed on that image.
`copy_from_kernel_nofault`/`_prb_read_valid` first reach GS (U); former also
retains incoming fault-result context obligation (P7).

[Local carry](../../results/p-local-carry-20261010.tar.gz): paired four-function
outputs, raw stock loads, family differential, all-120 lift overlay/report.
L1 `c8da94d59` adds `local_bit64_carry`; old void/locked contracts remain.
Matching image/BTF: `.build/p-local-carry-kernel-20261010/` (60 bindings).
Canonical BTF lacks carry descriptor: four controls unmapped. WK must explicitly
select matching image/BTF; no canonical headline gain.

Matching-L1 `c8da94d59` all-120 MC refresh: **34 lifted / 47 weak C-body alias
obligations / 39 unavailable**, zero losses. Active WK frozen compiler/canonical
BTF: **29 / 47 / 44**; different inputs. SC owns trampolines.
Prior configured-branch family: 1,024 separate native/eBPF KVM pairs, zero
differences; eleven CFG/register and ten batch host controls.
[Evidence](../../results/p-inert-ex-20261010.tar.gz).

Execution-context/stack state remains P7/P8; verifier semantics/limits unchanged.
All-eBPF boot/BusyBox untested.
[Full report/rounds](../../docs/history/2026-10-10-p-asm-files-rounds.md#carry-batch-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-p-asm-carry-batch-20261010.tar.gz).
