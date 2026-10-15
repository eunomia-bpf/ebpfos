# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **12/827 (1.45%)** observed; 110 active together | First-window median gaps 0–120 ns; activation cost not isolated |
| BusyBox paths | **8/1,012 (0.79%)** canonical trace members observed | First-window median gaps 0–120 ns; activation cost not isolated |

Latest RT callback-image cohort: 110 entries active together, 12 compiled scheduler functions observed; eight are canonical BusyBox trace members. Three CPU-stopper observations may come from publication. Nine functions have native timing samples: median gaps 0–120 ns, bounded first-window quantiles with omissions; activation-jump cost remains unisolated. Same-input comparisons cover208 cases in two functions, with108 active functions lacking a function differential. Whole-call stack drain/reclamation remain open. PX2 fixtures cover97/135,38 untimed, and add zero real-entry credit. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Target **kernel/sched (827 originals)**: **551 compiled / 178 own-body admitted / 82 closure-complete**; compiler `ec8368481`, image `0f682802abb4`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T172810Z/analysis.md). Delta compiled/own-body/closure: +0/+10/+0. First stops: 10 newly admitted /12 advanced phase /0 regressed. Own gains/losses: trace-forwarding wrappers 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 10/0. Incremental compiler refresh `462fe0ce6` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T183356Z/setup.md). Queued SC rule:12/34 ABI joins clear host codegen, zero measured admissions; five providers retain blockers. [Named exposure/145 join](../../docs/history/wk-runs/wk-narrow-import-exposure-20261015/analysis.md). Focused terminal-declaration replay recovers one unchanged body; no aggregate/entry credit. [Matching-image pair](../../docs/history/wk-runs/wk-terminal-authority-readback-20261015/analysis.md).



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

Cache bound: **192.43GB/200GB** by successful independent whole-cache du at18:44Z; collector continues. [Bytes/controls](../../docs/history/wk-runs/wk-cache-bound-20261015.md). [Published-build cleanup](../../docs/history/wk-runs/wk-pushed-build-cleanup-20261015T1645Z.md): 68 obsolete paths/1.38GB removed; [three more published scratch paths/11MB](../../docs/history/wk-runs/wk-pushed-scratch-retirement-20261015T1734Z.md) retired; [five more published diagnostic trees/6.85MB](../../docs/history/wk-runs/wk-pushed-diagnostic-retirement-20261015T1803Z.md) removed, with the active collector log retained. [Completed scheduler parent](../../docs/history/wk-runs/wk-scheduler-parent-retirement-20261015T1843Z.md) retired; three active builds retained. Canonical inputs stay in place; units/load objects retire after pushed analysis/CSVs; retain two completed full raw runs.
Active BusyBox `20261015T181307Z`: compiler `97ad2cdcb`, image `0f682802abb4`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T181307Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.
Completed BusyBox `20261015T161059Z`: of the original145 regressions, **9 newly admitted /22 advanced phase /36 regressed**; {'regressed': 36, 'unchanged first stop': 27, 'changed stop; direction unestablished': 49, 'advanced phase': 22, 'newly admitted': 9, 'position changed; direction unestablished': 2}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-result/busybox-145.md).
Scoped open boundary BusyBox: **21/1,012 (2.08%) with closure**; compiled 760, own-body 83; failures by owner: V 575; SC 164; P 118; U 72. 80% gap 789; image `9e5b95be82c8`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 823→760 (11 gained/74 lost, net -63); own_body_admitted 109→83 (24 gained/50 lost, net -26); closure_complete 23→21 (3 gained/5 lost, net -2); differing inputs, no isolated attribution. First stops: 24 newly admitted; 122 later-phase (unresolved_symbol92/btf_prototype13/native-address10/other4/btf_prototype2/argument-ABI1); 237 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-result/first-stop-classes.csv). Scheduler subset: trace-forwarding wrappers 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 4 gained/14 lost. Path blockers (overlapping): `do_no_restart_syscall` 868 (not_checked); `rep_movs_alternative` 842 (not compiled); `delta_to_ns_safe` 836 (not compiled). Uncompiled callees: `rep_movs_alternative` 842 (P/U/V/SC (callees)); `delta_to_ns_safe` 836 (P/U/V/SC (callees)); `generic_fillattr` 835 (V).
