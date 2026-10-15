# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **22/827 (2.66%)** observed; 135 active together | Median gaps −365 to +900 ns; double_rq_lock cost unavailable; activation cost not isolated |
| BusyBox paths | **10/1,012 (0.99%)** canonical trace members observed | Median gaps −109 to +140 ns; activation cost not isolated |

RT active:93 scheduler logic/42 probe stubs; observed:22 logic,10 canonical trace members. 18 bindings enter/one leaves; eight new bindings execute. Two no-effect hooks match four comparisons;133 active functions lack a differential. Failed136-entry workloads remain explicit; cohorts are not pooled. PX2 body fixtures add zero real-entry credit. Latest PX2 two-body RT121 fixture is a separate object; zero new entries. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; compiler `beb8d3f0ea2d`, image `2ffcf02c2e54`. Audited loads:17,602 (8,259 cached/9,343 fresh). [Counts/delta](../../docs/history/wk-runs/wk-20261014T114931Z.md). Sole full batch `143402Z` continues with P9 caches on compiler `2896cca7973c`, image `5b663475275d`; final counts pending. [Launch](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Target **kernel/sched (827 originals)**: **662 compiled / 234 own-body admitted / 79 closure-complete**; compiler `232687c6e`, image `fd393fbf0154`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/analysis.md). Delta compiled/own-body/closure: +0/+0/+0. First stops: 0 newly admitted /0 advanced phase /0 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 0/0. 627 exact cached verifier results;0 fresh KVM calls. [Caller-position recovery](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/completion.md). [Queued image:7,165 IDs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/packet-class-handoff.md). Incremental compiler refresh `18db88cc9` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/setup.md). Queued flexible-storage gain also needs [matching allocation metadata](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/storage-image-readback.md).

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

Cache bound: **192.81GB/200GB** by independent du at22:52Z; the collector reports189.98GB tracked. [Bound evidence](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Retired368 published paths/3.65GB, then62 paths/126.21MB; active inputs remain. [Cleanup/CSVs](../../docs/history/wk-runs/wk-scheduler-published-retirement-20261015T2059Z.md).
Active BusyBox `20261015T215234Z`: compiler `ec4d83996`, image `fd393fbf0154`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Serial queue: [packet-call image](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/packet-class-handoff.md) after publication/retirement. Root compilation: **783/1012**; 24 gains/1 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-compile/analysis.md).
Completed BusyBox `20261015T200434Z`: original145 regressions: **1 newly admitted /1 advanced phase /1 regressed**,138 unchanged;4 cause changes have unestablished direction. [Commit/lane attribution](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z-result/busybox-145.md).
Scoped open boundary BusyBox: **18/1,012 (1.78%) with closure**; **760 compiled /109 own-body admitted**; 80% gap792; image `0f682802abb4`. [Classes/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z-result/analysis.md). Delta:compiled0, own4 gained/1 lost, closure0; differing inputs prevent isolated attribution. First stops:**4 newly admitted /9 advanced phase (unit-ABI) /2 regressed**. [Causes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T200434Z-result/first-stop-classes.csv). Scheduler subset:0 gains/0 losses in every kind. Path blockers (overlapping):`do_no_restart_syscall`894 unchecked; uncompiled callees:`rep_movs_alternative`877, `delta_to_ns_safe`872 (P/U/V/SC), `__d_alloc`870 (SC).
