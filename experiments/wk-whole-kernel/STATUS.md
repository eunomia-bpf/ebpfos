# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **22/827 (2.66%)** observed; 135 active together | Body-span median gaps −170 to +845 ns; p99 up to885,640 ns/31 samples; binding jump excluded |
| BusyBox paths | **10/1,012 (0.99%)** canonical trace members observed | Body-span median gaps −130 to +50 ns; binding jump excluded |

RT active:93 scheduler logic/42 probe stubs; observed:22 logic,10 canonical trace members. All22 timed; observer fix adds no bindings/admissions. Body spans exclude binding jump/full caller cost. Two no-effect hooks match four comparisons;133 active functions lack a differential. Earlier failed136-entry workloads remain explicit. PX2 latest:five unobserved logic bodies on exactRT137,107/137 historically timed/30 untimed; zero new real entries. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; compiler `beb8d3f0ea2d`, image `2ffcf02c2e54`. Audited loads:17,602 (8,259 cached/9,343 fresh). [Counts/delta](../../docs/history/wk-runs/wk-20261014T114931Z.md). Sole full batch `143402Z`: **17,720 originals +501 auxiliaries compiled** on `2896cca7973c`, image `5b663475275d`; own-body/closure pending. No matching-image production baseline. Top compiler stops:indirect2,092/native-address485(SC). [Compiler checkpoint](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Target **kernel/sched (827 originals)**: **662 compiled / 234 own-body admitted / 79 closure-complete**; compiler `232687c6e`, image `fd393fbf0154`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/analysis.md). Delta compiled/own-body/closure: +0/+0/+0. First stops: 0 newly admitted /0 advanced phase /0 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 0/0. 627 exact cached verifier results;0 fresh KVM calls. [Caller-position recovery](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T215253Z/completion.md). [Queued image:7,165 IDs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/packet-class-handoff.md). Incremental compiler refresh `18db88cc9` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/setup.md). Queued flexible-storage gain also needs [matching allocation metadata](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/storage-image-readback.md). Compiler-only checkpoint: **662/827** (0 gains/0 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/sched-compile/analysis.md).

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

Cache bound: **192.46GB/200GB** by independent du at23:27Z; the collector reports189.98GB tracked. [Bound evidence](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Retired368 published paths/3.65GB, then62 paths/126.21MB; active inputs remain. [Cleanup/CSVs](../../docs/history/wk-runs/wk-scheduler-published-retirement-20261015T2059Z.md).
Active BusyBox `20261015T215234Z`: measurement audited; evidence push and retirement pending. Serial queue: [7,165-entry packet image](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T225224Z/packet-class-handoff.md), with newer committed compiler repairs coalesced before launch.
Completed BusyBox `20261015T215234Z`: original145 regressions: **5 newly admitted /22 advanced phase /1 regressed**;17 now own-admitted,77 unchanged,40 cause/position changes unestablished. [Commit/lane attribution](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/busybox-145.md).
Scoped open boundary BusyBox: **783 compiled /154 own-body admitted /18 closure-complete of1,012 (1.78%)**;80% gap792. [Audited result/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/completion.md). Delta compiled/own/closure:+23/+45/+0;own46 gained/1 lost (`clear_inode`);closure1 gained/1 lost. First stops:**46 newly admitted /132 advanced phase (86 caller args,22 fixed-memory,21 indirect;1 each storage/unit-ABI/binding) /8 regressed**. [Every cause/position](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/first-stop-functions.csv). Scheduler subset:12 logic own gains/0 losses;tracing/boot wrappers0/0, not an827-function module delta. Loads:780 exact receipts,17 cached/763 fresh. Path blockers(overlapping):unchecked `do_no_restart_syscall`909;uncompiled `rep_movs_alternative`890, `delta_to_ns_safe`885, `__d_alloc`883(SC). [Regression owner/input handoff](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/regression-owner-handoff.csv).
