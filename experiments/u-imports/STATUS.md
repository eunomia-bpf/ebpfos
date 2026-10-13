# U — generic effect compiler rules

[Private construction/CSV](private-construction-20261013.md): generic source
confinement distinguishes self-links from publication. With the real initializer,
all7 normal constructor fields retain source values;6 have source NULL checks.
First-chunk/every-writer phase facts and effective field reads remain unresolved.
210 host controls and2048 separate-native heap records pass. One scoped pair
still rejects md_blocks arithmetic63/60 processed and caller restart40/53.
Gains0; production annotations+0/total1, fixture malloc attribute1. Allocator
pair only; registration parked, next containing WK acceptance remains pending.

[Initializer field effects/CSV](initializer-field-effects-20261013.md): source
cell forwarding and guarded caller return-noalias prove the actual metadata
initializer preserves md_blocks through its array cursor. Later VM-area/trace
calls retain unresolved constructor guarantees; all effective tables stay
exact.176 host controls pass;2048 private heap records match separate Linux.
Scoped allocator still rejects nullable arithmetic63/60 processed and caller
restart40/53. Gains0; production annotations+0/total1, test malloc attribute1.
Only the allocator pair remains U priority; registration parked, WK pending.

[Constructor call effects/CSV](mapped-construction-20261013.md): exact helper
writes now retain sequential field values at actual-storage constructor calls.
67 call controls plus36 effects/26 returned/25 existing controls pass;2048
complete fixture records match separate native Linux. One scoped allocator
pair retains nullable md_blocks arithmetic63/60 processed and outer restart
40/53 processed. Both original constructor guarantees remain unresolved;
writer/nullability tables stay exact. Gains0, annotations+0/total1. Registration
is parked; allocator846/845 BusyBox blockers remain the only U priority.

[Buffer registration/CSV](buffer-registration-20261013.md): kernel f99b9b3df
moves the existing family to the common hook with the same syscall-only
filter. Paired KVM init changes -E2BIG to0;12 syscall services execute and12
raw-tracepoint calls reject at the intended permission check. No budgets,
descriptors or annotations change. Current native binding admits romsignature26
on both images; linked PCI reaches loop157/165 processed, xstate still cannot
open unresolved __raw_xsave_addr. Core allocator nullable md_blocks and caller
restart remain. Image de9f4517e75f is available for WK; containing credit pending.

[Source-call effects/CSV](source-field-effects-20261013.md): actual allocator
helpers preserve the md_blocks slot; loaded-child aliases keep constructors
unresolved.36 new controls and existing suites pass;2048 helper-writing
constructor records match separate native Linux. One four-original KVM group
retains bitmap430/caller433; allocator nullable arithmetic60 and caller restart53
remain. Zero gains, annotations+0/total1. WK140427 now reports allocator846/845
BusyBox blockers and three U registration losses; regression checking follows.

[Returned-field summary/CSV](returned-field-progress-20261013.md): source
root/NULL returns are separated in the existing constructor analysis.
Seven/six allocator field results remain unresolved across later calls;
writer and nullable tables stay exact.26 new,25 existing postcondition and
10 writer and55 call controls pass;2048 full constructor records match separate Linux.
One four-original KVM group retains bitmap430/caller433 admission;
pcpu_next_md_free_region still rejects nullable md_blocks arithmetic60,
and pcpu_chunk_refresh_hint still rejects the outer restart53. Zero gains,
annotations+0/total1. These two paths remain U's only priority; WK pending.

[Callback buffer regression/CSV](callback-buffer-regression-20261013.md):
tnum_sbin's source65-byte writer contract survives outlining, and exact
private6-bit counter encodings preserve both source intervals. Original
admits at166;2048 full calls match separate native Linux. Seven emitter
controls and four core/caller originals checked together; bitmap430/433
retain admission, allocator nullable md_blocks60 and outer restart53 remain.
NULL/undersized callers reject;768 host indexed calls and existing suites
pass. One scoped recovery, annotations+0/total1; WK closure credit pending.

Current work follows the [declared native stage](../../docs/native-set.md#assembly-in-this-stage):
U owns source nullability, every-writer/phase facts and valid arguments in the
eBPF logic above the declared functions. Remaining CPU assembly boundaries
follow that page; existing CPU operations and the measurements below remain.
The CPU arithmetic repair `c16434c57` reused the landed GS addition and
added zero KOperation descriptors. The scope change itself added no execution
or annotation.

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
