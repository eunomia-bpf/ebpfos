# U — generic effect compiler rules

[Indexed CPU-global stores/CSV](indexed-gs-stores-20261012.md) now retain source
indices through the original-area binding. Original
`__bpf_local_storage_insert_cache` compiles; its standalone load opens neither
body nor closure because the real spinlock slow-path callee is missing.
An initial modified-template rejection is fixed by keeping constant symbol
and field offsets in the existing payload. 33 host controls and 2,048
separate-native source records pass; unchecked indices and missing authority
still reject. Zone/ring objects remain byte-identical. No original admission
gain; WK containing measurement pending. Annotations added 0, total 1.

[Scalar GS compare-and-exchange/CSV](gs-compare-20261012.md) now binds all four
widths through the typed original CPU area. Original `mod_node_page_state`
compiles; its KVM load rejects the nullable node argument before CPU storage
(17 processed instructions). 102 host controls, 40 KVM load controls
(8 admit/32 reject), 1,024 new source records and 4,096 direct register records
pass against separate native Linux; existing XADD retains 1,024 matches.
Fixture-free image `a36639b47115` boots and admits four load-only widths.
No original admission gain; WK containing measurement pending.
Annotations added 0, total 1. Zone already compiles but rejects nullable formal
memory; ring rejects nullable descriptor arithmetic. Indexed pointer stores,
CPU object producers, publication phases and retry termination remain open.

[Previous narrow XADD/CSV](narrow-gs-xadd-20261012.md) compiles original node
increment/decrement. WK [containing check](../../docs/history/wk-runs/wk-hubs-20261012T070417325153Z.md)
confirms six-hub delta 0/0/0; their nullable node arguments still reject.

[Source-checked writer facts/CSV](guarded-writer-facts-20261012.md) now use
store-site dominance, including Linux IR that permits address zero. 31 fact
controls, nine bounded-writer controls and 2,048 separate-native KVM guarded
store records pass. Seven core queries retain all five tables; no field
promotion or original admission gain. WK's
[containing check](../../docs/history/wk-runs/wk-hubs-20261012T060139233292Z.md)
confirms six-hub delta 0/0/0, with no diagnostic changes.
Annotations added 0, total 1.

[Variable GS operands/CSV](variable-cpu-addresses-20261012.md) now emit the
zone and SRCU notifier bodies in a scoped compiler pair. 69 host controls
and 1,024 separate-native KVM records pass; unchecked indices and NULL still
reject. Zone's scoped load stops at its nullable formal before the CPU reload;
ring still rejects its maybe-NULL descriptor at 32 instructions. No original
admission gain or new non-null field. WK's
[containing scoped check](../../docs/history/wk-runs/wk-hubs-20261012T052253071530Z.md)
confirms zone compiles: six-hub delta +1 compiled / +0 admitted / +0 closed;
zone now rejects nullable memory access and ring retains nullable arithmetic.
Annotations added 0, total 1. The preceding `83ff19e9c` writer repair has WK
containing six-hub delta 0/0/0.

[Module-assembly writer repair/CSV](module-writer-facts-20261012.md) prevents
omitted assembly effects from creating a non-null candidate. 22 fact controls,
nine bounded-writer controls, 1,024 native NULL stores and 2,048 separate-native
compatibility records pass. Core tables are unchanged; zero original admission
gains, containing WK six-hub delta 0/0/0. Annotations added 0, total 1.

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
