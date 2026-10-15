# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **12/827 (1.45%)** observed; 110 active together | First-window median gaps 0–120 ns; activation cost not isolated |
| BusyBox paths | **8/1,012 (0.79%)** canonical trace members observed | First-window median gaps 0–120 ns; activation cost not isolated |

Latest RT callback-image cohort: 110 entries active together, 12 compiled scheduler functions observed; eight are canonical BusyBox trace members. Three CPU-stopper observations may come from publication. Nine functions have native timing samples: median gaps 0–120 ns, bounded first-window quantiles with omissions; activation-jump cost remains unisolated. Same-input comparisons cover208 cases in two functions, with108 active functions lacking a function differential. Whole-call stack drain/reclamation remain open. PX2 fixtures cover100/135,35 untimed, and add zero real-entry credit. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | native | original native kfunc: _copy_from_user; callers are separate verification units | P |
| `copy_from_kernel_nofault` | no | native | original native kfunc: copy_from_kernel_nofault; callers are separate verification units | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | native | original native kfunc: __SCT__apic_call_read; callers are separate verification units | SC |
| `__ebpfos_bound_apic_call_write` | no | native | original native kfunc: __SCT__apic_call_write; callers are separate verification units | SC |
| `__mod_zone_page_state` | no | native | original native kfunc: __mod_zone_page_state; callers are separate verification units | U |
| `_prb_read_valid` | no | native | original native kfunc: _prb_read_valid; callers are separate verification units | U |
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; image2ffcf02c2e54, frozen compilerbeb8d3f0ea2d.17,602 audited load records (8,259 exact cached/9,343 fresh); all131 missing-record retries complete, with unchanged limits/configuration. Historical pre-215e context delta−300/+423/+230 changes compiler/image/boundary; no isolated causal attribution. Its BusyBox subset is756/93/91, separate from the scoped measurement below. [Full data](../../docs/history/wk-runs/wk-20261014T114931Z.md), [recovery/CSV](../../docs/history/wk-runs/wk-20261014T114931Z-publication-recovery.md). Whole image active `143402Z`: sole PID3324154, source2896cca7973c, matching image5b663475275d and published BusyBox124019 support. Compilation/admission/closure pending; P9 stages/verdicts reuse unchanged content. [Launch/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Target **kernel/sched (827 originals)**: **551 compiled / 189 own-body admitted / 78 closure-complete**; compiler `462fe0ce6`, image `0f682802abb4`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T183356Z/analysis.md). Delta compiled/own-body/closure: +0/+11/-4. First stops: 19 newly admitted /39 advanced phase /16 regressed. Own gains/losses: trace-forwarding wrappers 0/0; boot initstub wrappers 1/0; scheduler logic and initialization 18/8. [Eight loss inputs/objects](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T183356Z/own-loss-input-readback.md) are audited. [Cached terminal-authority repair](../../docs/history/wk-runs/wk-terminal-authority-preparation-20261015/analysis.md) has zero immediate gain on the current earlier-stop frontier. Incremental compiler refresh `4c354e7af` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T194939Z/setup.md).



Cause-only ranking, completed full run; idioms remain breakdowns in the linked data.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9503 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2125 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 769 | V |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 531 | V |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 375 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 280 | V |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 266 | P |
| lock_state: libbpf: extern (func ksym) '<symbol>': not found in kernel or module BTFs | 264 | U |
| other: # type=scalar expected=fp | 239 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Compiled functions blocked by uncompiled callees (overlapping): `fwnode_get_next_parent`8,072; `fwnode_count_parents`, `fwnode_full_name_string`, `fwnode_get_nth_parent`, `fwnode_string`8,055 each(SC). Real internal bodies and all named checks are required; unavailable dependencies receive no placeholders.

Cache bound: **190.00GB/200GB** in the latest successful collector cycle; collector continues. Previous independent whole-cache du at19:29Z was194.19GB. [Bytes/controls](../../docs/history/wk-runs/wk-cache-bound-20261015.md). [Published-build cleanup](../../docs/history/wk-runs/wk-pushed-build-cleanup-20261015T1645Z.md): 68 obsolete paths/1.38GB removed; [three more published scratch paths/11MB](../../docs/history/wk-runs/wk-pushed-scratch-retirement-20261015T1734Z.md) retired; [five more published diagnostic trees/6.85MB](../../docs/history/wk-runs/wk-pushed-diagnostic-retirement-20261015T1803Z.md) removed, with the active collector log retained. [Completed scheduler parent](../../docs/history/wk-runs/wk-scheduler-parent-retirement-20261015T1843Z.md) retired; three active builds retained. Canonical inputs stay in place; units/load objects retire after pushed analysis/CSVs; published historical raw is deleted under the urgent operator instruction, preserving active consumed inputs only.
Active BusyBox `20261015T200434Z`: compiler `6aeb17076`, image `0f682802abb4`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.
Completed BusyBox `20261015T181307Z`: of the original145 regressions, **4 newly admitted /46 advanced phase /21 regressed**; {'position changed; direction unestablished': 8, 'advanced phase': 46, 'regressed': 21, 'unchanged first stop': 48, 'changed stop; direction unestablished': 18, 'newly admitted': 4}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T181307Z-result/busybox-145.md).
Scoped open boundary BusyBox: **18/1,012 (1.78%) with closure**; compiled 760, own-body 106; failures by owner: V 658; SC 120; U 95; P 33. 80% gap 792; image `0f682802abb4`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T181307Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 760→760 (0 gained/0 lost, net +0); own_body_admitted 83→106 (26 gained/3 lost, net +23); closure_complete 21→18 (0 gained/3 lost, net -3); differing inputs, no isolated attribution. First stops: 26 newly admitted; 174 later-phase (entry-trust98/unresolved_symbol60/component_link12/component_link2/other2); 40 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T181307Z-result/first-stop-classes.csv). Scheduler subset: trace-forwarding wrappers 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 3 gained/0 lost. Path blockers (overlapping): `do_no_restart_syscall` 893 (not_checked); `rep_movs_alternative` 872 (not compiled); `delta_to_ns_safe` 867 (not compiled). Uncompiled callees: `rep_movs_alternative` 872 (P/U/V/SC (callees)); `delta_to_ns_safe` 867 (P/U/V/SC (callees)); `__d_alloc` 865 (SC).

Urgent disk cleanup: **368 published WK paths /3.65GB allocated removed**; active inputs retained, three batches continue. [Removal analysis/CSV](../../docs/history/wk-runs/wk-urgent-disk-retirement-20261015T2030Z.md).
