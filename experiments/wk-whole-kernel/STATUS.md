# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **8/827 (0.97%)** observed; 116 active together | First-window median gaps −90 to+90 ns; activation cost not isolated |
| BusyBox paths | **8/1,012 (0.79%)** canonical trace members observed | First-window median gaps −90 to+90 ns; activation cost not isolated |

Current RT active set:74 scheduler logic/42 generated probe stubs; all8 observed functions are logic and canonical trace members. Eight functions have native timings; one empty-input/no-effect case matches twice,115 active functions lack a differential.17 bindings enter/4 prior source-omitted bindings are absent; cohorts differ. PX2 current-object historical body timings cover82/106; latest fixture times4 logic bodies separately. Fixtures add zero real-entry credit. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; compiler `beb8d3f0ea2d`, image `2ffcf02c2e54`.17,602 audited loads:8,259 cached/9,343 fresh. Its BusyBox subset is756/93/91. [Counts/delta](../../docs/history/wk-runs/wk-20261014T114931Z.md). Sole full batch `143402Z` continues on compiler `2896cca7973c`, image `5b663475275d`; final counts pending. P9 reuses unchanged stages/verdicts. [Launch](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Target **kernel/sched (827 originals)**: **662 compiled / 234 own-body admitted / 79 closure-complete**; compiler `4f73cbf6b`, image `fd393fbf0154`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T205136Z/analysis.md). Delta compiled/own-body/closure: +109/+41/-3. First stops: 46 newly admitted /129 advanced phase /8 regressed. Own gains/losses: trace-forwarding wrappers 38/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 8/5. Own bodies:151 logic/43 probe stubs/38 trace forwarders/2 boot wrappers; closure:37 logic/42 stubs. [Kind totals](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T205136Z/function-kinds.csv). Incremental compiler refresh `232687c6e` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/setup.md). Next: [SC211 compiler refresh](../../docs/history/wk-runs/wk-sc211-queues-20261015T2202Z.md), serialized after this active run. [Five lost logic admissions: contracts/stops](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T205136Z/regression-formal-contracts.md).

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

Cache bound: **192.37GB/200GB** by independent du at22:18Z; the collector reports189.99GB tracked. [Bound evidence](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Retired368 published paths/3.65GB, then62 paths/126.21MB; active inputs remain. [Cleanup/CSVs](../../docs/history/wk-runs/wk-scheduler-published-retirement-20261015T2059Z.md).
Active BusyBox `20261015T215234Z`: compiler `ec4d83996`, image `fd393fbf0154`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Serial queue: [SC211 compiler refresh](../../docs/history/wk-runs/wk-sc211-queues-20261015T2202Z.md) after publication/retirement.
Completed BusyBox `20261015T200434Z`: of the original145 regressions, **1 newly admitted /1 advanced phase /1 regressed**; {'unchanged first stop': 138, 'regressed': 1, 'advanced phase': 1, 'changed stop; direction unestablished': 4, 'newly admitted': 1}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z-result/busybox-145.md).
Scoped open boundary BusyBox: **18/1,012 (1.78%) with closure**; compiled 760, own-body 109; failures by owner: V 652; SC 120; U 96; P 35. 80% gap 792; image `0f682802abb4`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 760→760 (0 gained/0 lost, net +0); own_body_admitted 106→109 (4 gained/1 lost, net +3); closure_complete 18→18 (0 gained/0 lost, net +0); differing inputs, no isolated attribution. First stops: 4 newly admitted; 9 later-phase (unit-ABI9); 2 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z-result/first-stop-classes.csv). Scheduler subset: trace-forwarding wrappers 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 0 gained/0 lost. Path blockers (overlapping): `do_no_restart_syscall` 894 (not_checked); `rep_movs_alternative` 877 (not compiled); `delta_to_ns_safe` 872 (not compiled). Uncompiled callees: `rep_movs_alternative` 877 (P/U/V/SC (callees)); `delta_to_ns_safe` 872 (P/U/V/SC (callees)); `__d_alloc` 870 (SC).
