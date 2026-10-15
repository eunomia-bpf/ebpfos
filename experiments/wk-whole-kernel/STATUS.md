# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **6/827 (0.73%)** observed; 103 active together | First-window median gaps −20 to+260 ns; activation cost not isolated |
| BusyBox paths | **5/1,012 (0.49%)** canonical trace members observed | First-window median gaps −20 to+260 ns; activation cost not isolated |

Current RT active set:61 scheduler logic/42 generated probe stubs; all6 observed functions are logic. Five functions have native timings; one void/no-memory case has two versioned comparisons,102 active functions lack a differential.18 bindings are new/25 prior absent; cohorts differ. Publication-sensitive task_tick_stop adds0 BusyBox credit. PX2 historical fixtures cover100/135; latest106-original object times7 logic bodies separately. Fixtures add zero real-entry credit. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Target **kernel/sched (827 originals)**: **553 compiled /193 own-body admitted /82 closure-complete**; compiler `4c354e7af`, image `0f682802abb4`. Delta **+2/+4/+4**,0 losses; gains:4 logic,0 trace/boot wrappers. Own bodies:148 logic/43 tracing stubs/2 boot wrappers; [kind totals](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T194939Z/function-kinds.csv). First stops:4 newly admitted /3 advanced (ABI mismatch) /0 regressed. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T194939Z/analysis.md), [gains/attributions](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T194939Z/completion.md). Coherent-image successor `205136Z`, compiler `4f73cbf6b`, is running; [setup/CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T205136Z/setup.md). Its serial [compiler follow-up](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T205136Z/queued-followup.md) includes SC’s checked-callback ABI fix; it waits for publication and retirement.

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

Compiled functions blocked by uncompiled callees (overlapping): `fwnode_get_next_parent`8,072; `fwnode_count_parents`, `fwnode_full_name_string`, `fwnode_get_nth_parent`, `fwnode_string`8,055 each(SC). Real internal bodies and all named checks are required; unavailable dependencies receive no placeholders. Cache bound: **193.40GB/200GB** by independent du at20:56Z; the collector reports190.00GB tracked. [Bound evidence](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Retired368 published paths/3.65GB, then62 paths/126.21MB; active inputs remain. [Cleanup/CSVs](../../docs/history/wk-runs/wk-scheduler-published-retirement-20261015T2059Z.md).
Active BusyBox `200434Z`: compiler `6aeb17076`, image `0f682802abb4`; compilation/admission/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z.md). Serial [coherent-image queue](../../docs/history/wk-runs/wk-coherent-queue-20261015T2042Z.md) waits for publication; P’s38 control recoveries are all scheduler trace wrappers,0 BusyBox trace members. Root compilation: **760/1012**; 0 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z-compile/analysis.md).
Original145 regressions in completed BusyBox `181307Z`: **4 newly admitted /46 advanced /21 regressed**; [all commit/lane attributions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T181307Z-result/busybox-145.md).
Scoped open boundary BusyBox `181307Z`: **760 compiled /106 own-body admitted /18 closure-complete of1,012 (1.78%)**;80% target gap792. Delta0/+23/-3; first stops26 new /174 advanced /40 regressed. Scheduler gains:3 logic,0 wrappers. Blockers (overlap): `do_no_restart_syscall`893 unchecked; uncompiled `rep_movs_alternative`872, `delta_to_ns_safe`867, `__d_alloc`865. [Counts/classes/advances](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T181307Z-result/analysis.md).
