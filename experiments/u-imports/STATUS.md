# U — generic effect compiler rules

Current work follows the [declared native stage](../../docs/native-set.md#assembly-in-this-stage):
U owns source nullability, every-writer/phase facts and valid arguments in the
eBPF logic above the declared functions. Remaining CPU assembly boundaries
follow that page; existing CPU operations and the measurements below remain.
The CPU arithmetic repair `c16434c57` reused the landed GS addition and
added zero KOperation descriptors. The scope change itself added no execution
or annotation.

Current compiler step: [cyclic source pointers/CSV](cyclic-pointer-20261013.md).
Calls and stores share grounded source-origin analysis; exact source checks
still prove non-null, and proof cycles, integer addresses, poison and undefined
values refuse. Canonical argument facts1213 to1223;119 argument/55 field
controls pass. All33 KVM contracts pass;2048 source results match separate
native Linux. Both primitive fixture versions already admit at210 processed;
no original/BusyBox gain or field read promotion is claimed. Annotations+0,
total1; next containing WK run remains pending. The active WK run has frozen
its earlier compiler and continues independently.

[Regression and loop screen/CSV](regression-and-loop-screen-20261013.md)
distinguishes eight cached loss receipts and a scoped CPU bit-clear admission
from same-context WK recovery. Six source loop queries establish no additional
original admission; bitmap and allocator completion remain the BusyBox priority.

Previous scoped step: [source stack objects/CSV](prefix-locals-20261013.md).
The cut preserves fixed original objects whose address effects end before all
resumptions; ACPI's diagnostic step/group each match 7,960 separate-native KVM
results. All six priority implementations retain named admission; bitmap caller
state shrinks 8 bytes, allocator child 8/caller 24. Three host object variants
complete 3,600 cases and six refusals pass. Annotations+0/total1, new contracts,
KOperations and kernel changes0; original/BusyBox gains0. Original-entry
completion, typed records and next WK acceptance remain open.

[Relative cursors/CSV](relative-cursors-20261013.md) retain the prior 4,096
before/after string comparisons and their measured record/work trade-off.

[Carried bitmap progress/CSV](bitmap-word-20261012.md) proves the exact
initial/backedge word/index pair and exposes32/64 finite visits. Original
hrtimer_bases_first admits on the same scoped L1 image: before rejects at186,
after named body and real read helpers pass at81269 processed. Completed
WK212637 now admits and closes it, with changed compiler/image context;
no isolated full-run attribution.22 word controls,21 cursor controls
and2048 separate-native ordered results/five packet guards pass. Source
arithmetic and authority stay unchanged; no pointer, array or phase permission
follows. Annotations+0/total1 and new KOperations0; zone/ring proofs stay open.

[Selected source pointers/CSV](selected-pointer-20261012.md) uses the source
selector's NULL implication for its exact value arm; every alternative still
needs proof. Caller candidates1206 to1213, no losses; one additional store
address candidate, all1643 fields remain nullable and zone/ring facts unchanged.
110 argument/51 field controls and compatibility checks pass;33 actual KVM
contracts pass and2048 stored results match separate native Linux. Primitive
fixture before/after both admit at94 processed; no original admission gain or
new BusyBox-path fact. Annotations+0/total1, new KOperations0; next WK acceptance
pending, real callees and publication/lifetime remain open.

The latest completed [WK212637 readback/CSV](wk-212637-readback-20261013.md)
has197 loop bounds and184 jump-limit failures; BusyBox closure55/1,012.
hrtimer_bases_first now admits and closes in changed compiler/image context.
The two priority roots each block848 overlapping paths. Compact saved flags
omit loss causes, so the28 admission losses have no new lane attribution here. Original-source producers,
field construction/publication and the priority zone/ring states remain open.
Historical `235356Z` and earlier results retain their original contexts in
their linked reports; the scoped CPU-mask pair remains a separate same-image
comparison, not isolated attribution for this full run.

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
exposes `__mod_zone_page_state` (12,625 overlapping blocked roots). Later
scoped checks compile its GS byte accesses and reject its nullable formal
before the CPU reload. `_prb_read_valid` compiles and rejects its nullable
descriptor; both retain unchanged field tables after the instruction-result
writer repair. CPU producers and checked publication phases remain required.
Stock `per_cpu_ptr` remains nullable and scalar storage read-only; neither
historical offset regression is credited as recovered.

[Whole-image verdicts](../wk-whole-kernel/STATUS.md),
[strict memory matrix](typed-store-landing-20261010.md),
[earlier lane history](../../docs/history/2026-10-11-u-imports-status-detail.md).
