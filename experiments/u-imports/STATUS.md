# U — generic effect compiler rules

[Later assembly restoration/CSV](late-asm-witnesses-20261012.md) fixes an
initializer-rule regression: newly introduced opaque assembly restores retired
data and debug throughout the dependency graph. **194 checks / 16 cases**,
26 compatibility cases, native KVM restored-word control and **1,024/1,024**
separate-native GS records pass. Real nofault-copy and all tables stay identical;
its argument contract still stops admission. New correction WK check pending;
annotations +0 / total 1.

[Bounded pointer writers/CSV](bounded-pointer-writers-20261012.md) include
LLVM-bounded array NULL/poison stores in the shared field fact, once per source
store. **34 host cases pass**, and **2,048/2,048** separate-native KVM records
match. All loading permissions remain unchanged; five constructor queries
and two core loads retain their old facts/refusals. **Zero admission gains**,
[WK containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T032151202889Z.md) confirms six-hub delta 0/0/0. Annotations +0 / total 1.

[Source-only CPU initializers/CSV](cpu-initializer-witnesses-20261012.md) retain
definitions and debug evidence without emitting copied data. Thirteen source-use
cases pass 134 assertions, plus 26 compatibility cases; all paired facts and
authority tables remain identical. Real nofault-copy now opens and loads BTF;
KVM stops before its body on an unsized first argument at five instructions.
**Zero admission gains**; [WK containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T030809365904Z.md) confirms the copied-data stop disappears, six-hub delta 0/0/0. Fresh four-CPU GS
differential: **1,024/1,024** separate-native matches. Annotations +0 / total 1.

[CPU initializer accounting/CSV](cpu-initializers-20261012.md) includes retained
template constants under the same original field as GS stores. **51 host
controls pass**; authority tables and input IR stay unchanged, all fields
remain effectively nullable. Real nofault-copy also clears the GS stop but
KVM open fails on `init_stack`'s missing BTF binding; no verifier verdict or
admission gain. Annotations +0 / total 1; publication proof remains open.

[CPU linked-source repair/CSV](cpu-link-preparation-20261012.md) preserves the
native per-CPU section that the load driver erased before GS lowering.
Real `_prb_read_valid` and all six real callees now prepare; KVM reaches its
unchecked nullable descriptor and rejects at 32 processed instructions.
**Zero admission gains**; [WK containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T013553593767Z.md) confirms both CPU preparation stops disappear, six-hub delta 0/0/0. Full-image measurement remains pending. Read-only GS
execution matches **1,024/1,024** separate-native records across four CPUs.
Zone's dynamic index/live CPU producer remains open. Annotations +0 / total 1.

[Complete verifier logs/CSV](verifier-log-capacity-20261012.md) recover `lcm`
in focused KVM: the identical object and real GCD/helpers admit when the
8.85-MiB trace fits. Generic loader retries retain every full ENOSPC attempt,
without changing proof budgets; DMA still rejects at 8,193 jumps with its
complete trace. 4,466 separate-native LCM records and guards match. DMA's
sentinel-array extent/publication remains the outstanding measured regression;
next containing WK measurement pending, annotations +0 / total 1.

Latest completed WK `235356Z`: **17,650 compiled / 3,015 own-body admitted /
2,782 closure-complete**; +7/+13/+6 and no new losses versus `210138Z`, across
changed compiler/image context. [Named readback/CSV](wk-235356-readback-20261012.md)
confirms `llc_count_cores` newly admits and closes; `gcd`, `int_sqrt` and
`account_system_time` remain admitted and closed. DMA and both remote CPU
regressions persist; `lcm` still returns ENOSPC in this pre-retry run.
Regressions take priority. [Cursor-mask repair/CSV](bitmap-cpu-regressions-20261012.md)
newly admits ten original CPU-scan bodies in a focused same-image KVM pair;
full loads improve 2 to 12 of 14, and 2,048 separate-native traces match.
DMA's real-callee complexity remains open; the later log-capacity check above resolves `lcm`'s unmeasured context.
The earlier core-count repair is now confirmed by WK as described above.
The ten later cursor-mask repairs and the log retry await a containing full
measurement; `235356Z` started before those patches. Annotation
total 1, added 0. Historical `175901Z` results below retain their original scope.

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
