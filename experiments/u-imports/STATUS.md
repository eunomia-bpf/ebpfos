# U — generic effect compiler rules

[Constructor writers/CSV](allocator-writer-layout-20261013.md): original
allocator constructors now contribute7/6 pointer writer records, including
their possible-NULL md_blocks stores. Unresolved aliases stay28/29; all fields
remain nullable.10 new host controls,5 identity controls and25 postcondition
controls pass;2048 complete constructor records match separate native Linux.
One four-object KVM group retains bitmap/core-caller admission430/433;
allocator nullable arithmetic60 and caller outer restart53 remain. Zero new
admissions, annotations+0/total1; only these two paths remain U's priority.

[Two-core loop check/CSV](core-loop-progress-20261013.md): original
_find_next_bit admits at430 processed and its actual find_next_clump8 caller
at433;2048 complete pairs (4096 source calls) match separate native Linux.
The generic read-only periodic-state proof covers the full64-bit period;
no source cap, new KOperation or annotation. pcpu_next_md_free_region still
rejects nullable md_blocks arithmetic at60; its real pcpu_chunk_refresh_hint
caller rejects the outer restart loop at53. These two remain U's only
priority; allocator publication and progress facts are the next obligations.
Annotations+0/total1; WK/BusyBox closure credit pending.

[Callback scope repair/CSV](callback-debug-20261013.md): all28 WK missing-call-
location failures reproduce before and generate objects after. Three original
bodies gain named KVM checks; one full object loads, two stop at later callees.
512 complete static-callback control calls match separate native Linux,
including10000 helper calls/stores each. One34-object group retains last-bit
admission and five open BusyBox loops. Annotations+0/total1; containing WK and
BusyBox acceptance pending.

[Wider source interfaces/CSV](wide-loop-callbacks-20261013.md): original
`__zone_watermark_ok` admits at446 processed after an8193-jump stop at323447.
2048 complete calls match separate native Linux. Existing scalar packets keep
pointers and byte counts in registers. Six requested objects/tables unchanged:
last-bit admits, five loops remain open. One isolated gain; containing WK and
BusyBox acceptance pending; annotations+0/total1, new KOperations0.

Current work follows the [declared native stage](../../docs/native-set.md#assembly-in-this-stage):
U owns source nullability, every-writer/phase facts and valid arguments in the
eBPF logic above the declared functions. Remaining CPU assembly boundaries
follow that page; existing CPU operations and the measurements below remain.
The CPU arithmetic repair `c16434c57` reused the landed GS addition and
added zero KOperation descriptors. The scope change itself added no execution
or annotation.

Current compiler step: [short proved loops/CSV](short-loop-callbacks-20261013.md).
Original inactive_is_low now admits at407 processed versus the before
1,000,001 work stop; all2048 complete calls match separate native Linux.
Generic selection accepts short finite loops with several source choices;
ordinary completion and the proved source maximum remain unchanged.
The actual ten-load group retains int_sqrt and last-bit admission plus five
requested rejections. All six requested objects/tables remain identical.
Initial missing argument descriptions and a fixture call-convention mismatch
are retained and repaired. One isolated gain, annotations+0/total1;
containing WK/BusyBox measurement pending.

Previous compiler step: [multiple proved loops/CSV](multiple-loop-callbacks-20261013.md).
Original memcmp now admits at375 processed, with its source and real globals
checked; all2048 complete calls match separate native Linux. Checked compiler
counts cover every proved source loop; same-root pointer joins retain scalar
offsets. The initial pointer-state failure is retained and repaired. One final
nine-function group retains last-bit at505 and five requested rejections;
all six requested objects/tables are unchanged. Bitmap intersection admits
with the earlier rule, with no new-rule delta. One isolated original gain;
annotations+0/total1, containing WK/BusyBox measurement pending.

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
