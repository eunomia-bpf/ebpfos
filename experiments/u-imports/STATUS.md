# U — generic effect compiler rules

Current work follows the [declared native stage](../../docs/native-set.md#assembly-in-this-stage):
U owns source nullability, every-writer/phase facts and valid arguments in the
eBPF logic above the declared functions. Remaining CPU assembly boundaries
follow that page; existing CPU operations and the measurements below remain.
The CPU arithmetic repair `c16434c57` reused the landed GS addition and
added zero KOperation descriptors. The scope change itself added no execution
or annotation.

[Verbose-load recovery/CSV](log-quiet-20261012.md) makes the measurement
loader retain all saturated8/16/32/64MiB level2 attempts, then retry the same
object/authority at level1 and record that level. Actual KVM with default
limits preserves the before infinite-loop refusal and loads the identical
after-xstate object at848,652 processed,rc0/errno0. Named markers remain
required; function-info membership grants no body verdict. Four parser and
one resume controls pass. This adds no second compiler gain beyond642267a97;
its2048 separate-native trace/guard matches remain the differential. Next WK
acceptance pending, annotations+0/total1, no new KOperations.

[Nonzero bitmap starts/CSV](bitmap-start-20261012.md) extends the existing
source-progress proof to constant C>0, with the redundant bound B-C.
Original xfeature_get_offset starts at2: same-image quiet KVM pair rejects
before at187 processed and admits after at848,652; one focused original gain,
next WK acceptance pending.21 host controls and2048 separate-native ordered
traces/five packet guards pass. Verbose8/16/32/64MiB loads fail ENOSPC and
remain failed; identical-object level1 replay succeeds with actual kernel
program information. No new KOperation, annotation or field promotion;
U annotation total1. Timer/retry/array and zone/ring obligations remain open.

[Source checks of nullable joins/CSV](null-joins-20261012.md) admits NULL
alternatives to origin analysis, then requires the exact joined value's
source check. The field-origin walk now agrees; unchecked alternatives,
integer/poison and NULL arithmetic refuse. 99 argument / 44 field / 25
constructor / 56 cell plus9 integrated / 13 emitter controls pass; actual
NULL-PHI fixture source facts0/1, KVM66 processed /4 states and2048 separate
native matches. Source candidates1192 to1206, fourteen gained/no losses;
prep_new_page arg0 appears on463 BusyBox trace events but already admits in
prior WK. Original gains0, no field promotion, next containing WK check
pending. Zone/ring allocation, publication and caller closure remain open.
Annotations+0/total1; new KOperations0. Latest CPU-arithmetic containing
hub checkc16434c57b6c reports13/5/4 real units and fixed-hub0/0/0 on9534c876d19e;
its regression's affected original is outside that scoped hub population.

[Conditional source NULL checks/CSV](null-select-20261012.md) follows every
possible arm of a Boolean selection in the shared caller/store proof. An
unchecked arm or different reload refuses. 90 argument / 40 field / 25
constructor / 56 cell plus 9 integrated / 13 emitter controls pass. The
actual selected-condition fixture changes from zero source argument facts
to one, admits at99 processed / 9 states and matches2,048 separate-native
records. Canonical source candidates1,178 to1,192, fourteen gained formals
and no losses; zero new facts on the recorded BusyBox trace. Fields remain
nullable, original admission gains0, next containing WK check pending.
BusyBox loop review rejects a ten-digit name_to_int cap because signed
length wrapping permits2^31 iterations; retry and mutable metadata limits
remain open. Product annotations+0/total1, new KOperations0.

The latest completed WK115821 cohort has190 loop bounds and179 verifier
complexity failures; the post-native-set ranking is unmeasured. Original-source producers,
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
