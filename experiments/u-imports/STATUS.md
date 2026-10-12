# U — generic effect compiler rules

Latest completed WK `210138Z`: **17,643 compiled / 3,002 own-body admitted /
2,776 closure-complete**; sixteen own-body losses versus `175901Z`, without
per-rule attribution. Regressions take priority. [Cursor-mask repair/CSV](bitmap-cpu-regressions-20261012.md)
newly admits ten original CPU-scan bodies in a focused same-image KVM pair;
full loads improve 2 to 12 of 14, and 2,048 separate-native traces match.
DMA's real-callee complexity and `lcm`'s unmeasured context remain open.
The earlier core-count repair and two other bitmap roots already admit in
this focused context. Next containing full WK measurement pending; active
`235356Z` adopted the fixture-free image before this new patch. Annotation
total 1, added 0. Historical `175901Z` results below retain their original scope.

WK alone runs the whole image. Completed `175901Z`: **17,638 compiled /
3,012 own-body admitted / 2,784 closure-complete** of 20,965, with no losses.
[Completed U readback/CSV](wk-175901-readback-20261011.md): four halving searches,
two GS arithmetic writers and `bpf_preempt_disable` newly admit and close.
Image, compiler and authority transport changed; this is no isolated total
rule attribution. All twelve recovered U regressions remain admitted; the two
historical remote CPU-offset regressions remain open.
[Matching-L1 regression replay](remote-regressions-matching-L1-20261011.md)
retains both exact failures in two fresh focused KVM loads; no execution.
Completed `175901Z` uses matching L1 `3fde97bea` and its libbpf; the four halving
gains are measured. The scalar outlining, nested CPU-index and unsigned pair rules need
WK's next containing full run. No full batch launched by U.

[Source upper-bound candidate](source-loop-bounds-20261011.md): **0 gains**
in four paired core KVM loads; remaining BTF-parent/zone-outer loops reject.
Product edits withdrawn; existing halving gains and remote CPU regressions
remain as recorded below.

[Remote producer construction screen/CSV](percpu-producer-writers-20261011.md):
1,753 scoped storage-use records expose separate publication of unit offsets,
base and relocation table; mask escapes and allocation lifetime remain open.
No product change, new annotation, KVM run or admission gain in this step.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| [Original template addresses](cpu-template-addresses-20261011.md) | **0 gains**: `_cea_offset` now uses native section storage; both remote regressions still reject unbounded scalar CPU deltas. | **1,024/1,024** separate-native records on the unchanged valid GS path; 17 host binding controls pass. Rejected remote consumers never executed. Annotations +0. |
| [Unsigned pair progress](scalar-pair-progress-20261011.md) | **1 focused original gain:** `gcd`, both source branches and every scalar helper independently admitted. **Next containing WK run pending.** | **4,466/4,466** separate-native canonical results and unchanged input/guard words. Annotations +0. |
| [Nested source CPU indices](cpu-finite-indices-20261011.md) | **1 focused original gain:** `account_system_time`; its real `account_guest_time` callee also admits independently on matching L1. **Next containing WK run pending.** | **1,024/1,024** separate-native GS family records; three source slots, zero flags, wrapping additions and neighboring bytes. Existing carrier reused; annotations +0. |
| [Pure scalar shift-count boundaries](scalar-shift-counts-20261011.md) | **1 focused original gain:** `int_sqrt`; source and scalar helper independently admit. **Containing WK run pending**. | **4,446/4,446** canonical source results and packet guards match separate stock Linux; no counter or source check added. |
| [Proved source halving bounds](halving-loops-20261011.md), [core follow-up](halving-core-followup-20261011.md) | **WK +4, all closed:** `search_extable`, `cp_in_range16`, `cp_in_range32`, `btf_record_find`; previously not checked after a complexity stop. | **1,632/1,632** canonical core lookups and buffers match separate stock Linux; no installed exception-table or BTF-record execution. |
| [GS arithmetic and exact write footprints](percpu-arithmetic-20261011.md) | **WK +2, both closed:** canonical `account_user_time` / `account_guest_time`, including corrected authority transport. 34 unique KVM controls pass (24 valid, 10 refusals). Kernel **e87ba7d05** pushed before gitlink. | **1,024/1,024** separate-native source records; wraparound, ZF/SF and neighboring bytes. |
| [Original-area scalar stores](percpu-area-effects-20261011.md) | **WK +1, closed:** `bpf_preempt_disable`, including corrected authority transport. | **5,120/5,120** separate-native records across five instruction families; no actual preemption-state execution. |
| [Internal-map loader repair](map-ownership-20261011.md) | **3 isolated focused recoveries** of byte-identical objects; an earlier WK replay observed **136 selected map-loss recoveries** across changed artifacts, without isolated attribution. Original U regressions: 12/14 admitted; `init_cea_offsets` / `nr_processes` still reject. | **1,024/1,024** private data/bss/rodata state records match separate native Linux. |
| [LOCK AND/OR byte/halfword and proof scratch repair](locked-bits-20261011.md) | **WK pending:** three canonical callers compile; standalone objects lack real callee bindings. 20 KVM controls pass (10 valid plus 2 stock diagnostic admissions, 8 refusals). Both scratch counterexamples repaired. | **1,024/1,024** instruction-family source effects match separate native Linux; global source independently checked. |
| [Original-layout CPU operations](percpu-symbols-20261011.md), [immediate](percpu-stores-20261011.md) / [register stores](percpu-register-stores-20261011.md) | Scoped RCU admission; newest GS store callers emit. Whole-image credit pending; kernel previously **545b245f4**, pushed before gitlink. | Current-task/source priority **5/5**; both store families **1,024/1,024** separate native records. |

Annotations **1 total**, **0 added** by these scalar rules; no non-null promotion, instance arrays, raised budget or
inserted source checks. Scalar CPU writers, remaining GS RMW/cmpxchg, dynamic/remote/allocation
producers, phase/tagged-pointer proofs and the two historical CPU-offset
regressions remain open. All-eBPF boot/BusyBox untested.

WK's matching image is [built](../../docs/history/wk-runs/wk-typed-store-image-3fde97bea.md).
The current [whole-image ranking](../wk-whole-kernel/STATUS.md)
exposes `__mod_zone_page_state` (12,625 overlapping blocked roots): its
dynamic per-CPU object producer is required before its GS byte accesses.
Stock `per_cpu_ptr` remains nullable and scalar storage read-only; neither
historical offset regression is credited as recovered.

[Whole-image verdicts](../wk-whole-kernel/STATUS.md),
[strict memory matrix](typed-store-landing-20261010.md),
[earlier lane history](../../docs/history/2026-10-11-u-imports-status-detail.md).

Coordinator priority: `__mod_zone_page_state` and `_prb_read_valid`, then the
remaining CPU-storage cluster. [Bitmap regression repair/CSV](bitmap-scan-regression-20261011.md)
recovers `llc_count_cores` in paired focused KVM loads; 2,048 separate-native
results match, next containing WK run pending. [Typed template stores/CSV](cpu-pointer-stores-20261011.md)
make four tracing originals emit, with zero canonical admission credit;
2,048 separate-native effects match, seven negative controls reject, and
lowered pointer/NULL writers now enter conservative nullability tables.
Annotations +0, total 1. The zone's dynamic byte index remains the next proof.

[Core CPU counters/CSV](core-cpu-counters-20261011.md): kernel **172e759b3**
is pushed; byte/halfword GS arithmetic passes 50 host controls, 2 valid / 7
refused KVM loads and 2,048 separate-native effects. **Zero canonical gain**
yet; matching fixture-free image / containing WK run pending. The zone still
stops at its dynamic byte index. Actual compiled `_prb_read_valid` preparation
with real callees now emits and reaches a nullable descriptor rejection
before its GS read, with no body execution. Annotations +0, total 1.

[Shared BTF field identity/CSV](pointer-field-identity-20261011.md): embedded
and array views now contribute to one pointer-member nullability record.
Five new, twenty pointer-origin and thirty scalar-authority host controls
pass; five actual ring/zone writer functions retain byte-identical authority
tables. Zero admission credit or new execution; construction/publication and
image-wide writer checks remain open. Annotations +0, total 1.

[Fixture-free counter image/CSV](cpu-image-35c68d729-20261011.md): pushed
kernel **35c68d729** contains the narrow rule and passes matching KVM checks.
Bitmap regression remains admitted and 2,048 separate-native traces match;
both cores retain their recorded dynamic-address/nullable-descriptor failures.
Eight narrow descriptors present, private storage absent, configuration
unchanged. No new canonical gain; WK containing measurement pending.
