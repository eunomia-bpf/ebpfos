# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **0 complete modules**;22/827 previously observed; latest hit count unmeasured | Observer-free switch unmeasured; earlier body-span gaps −170 to +845 ns; binding jump excluded |
| BusyBox paths | **10/1,012 previously observed**; latest hit count unmeasured | Observer-free switch unmeasured; earlier body-span gaps −130 to +50 ns; binding jump excluded |

Latest tested group:135 partial bindings,93 logic/42 probe stubs,0 observers. All540 recorded entry/prefix records match;23 native caller sites decode to the entry JMP path. No functions added or new individual hit counts/timings. Earlier observer cohort reached22 logic/10 canonical trace members; its body spans exclude binding jump/full caller cost. Two no-effect hooks matched four comparisons;133 lacked a function differential. PX2 historical fixtures cover112/137 originals; those costs do not transfer to the new object. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

**Verifier limit caveat:** measured images `5b663475275d`, `b2893972db36`, `761ef67f61c9`, `7619d6a242d9` retain historical2,048 subprograms; upstream parent256. [Binary evidence](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md). Complete827-module stock-limit verification remains open.

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; compiler `beb8d3f0ea2d`, image `2ffcf02c2e54`. [Counts/delta](../../docs/history/wk-runs/wk-20261014T114931Z.md). Sole full batch `143402Z`: **17,720 originals +501 auxiliaries compiled** on `2896cca7973c`, image `5b663475275d`; own-body/closure pending. No matching-image production baseline. Top compiler stops:indirect2,092/native-address485(SC). [Compiler checkpoint](../../docs/history/wk-runs/wk-20261015T143402Z.md). Current compile-only stops:CPU/context assembly22, POP64r22, unsupported LLVM opcode4;256 emitted-callee preparation refusals.

Target **kernel/sched (827 originals)**: **778 compiled / 253 own-body admitted / 83 closure-complete**; compiler `bba4e9f46`, image `761ef67f61c9`. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T000746Z/analysis.md). Delta compiled/own-body/closure: +116/+20/+1. First stops: 21 newly admitted /108 advanced phase /4 regressed. Own gains/losses: trace-forwarding wrappers 1/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 1/0; scheduler logic and initialization 19/1. Next image:7,321 IDs; [KVM bootstrap/CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T000746Z/cpu-instance-handoff.md). Refresh `80f88aaf6` pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T013806Z/setup.md). Whole-source unit:827 originals linked; storage328→12→10, not compiled/verified/active. [Progress/CSV](../../docs/history/wk-runs/wk-runtime-progress-20261015/whole-module-progress-0200.md).

Completed full run, cause-only ranking; idioms in linked breakdowns.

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

Compiled functions blocked by uncompiled callees (overlapping): `fwnode_get_next_parent`8,072; `fwnode_count_parents`, `fwnode_full_name_string`, `fwnode_get_nth_parent`, `fwnode_string`8,055 each(SC). Real internal bodies required; unavailable dependencies receive no placeholders.

Cache bound: **193.72GB/200GB** by independent clean du at02:26Z; collector189.97GB tracked. [Bound/CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Retired9 published payloads/221.20MB; removed completed000746Z bootstrap7 files/links,4.55MB; active inputs retained. [Cleanup/CSV](../../docs/history/wk-runs/wk-bootstrap-retirement-20261016T0213Z.md).
Active BusyBox `20261015T235314Z`: compiler `99893581b`, image `b2893972db36`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z.md). Root compilation: **876/1012**; 93 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z-compile/analysis.md).
Completed BusyBox `20261015T215234Z`: original145 regressions: **5 newly admitted /22 advanced phase /1 regressed**;17 now own-admitted,77 unchanged,40 cause/position changes unestablished. [Commit/lane attribution](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/busybox-145.md).
Scoped open boundary BusyBox: **783 compiled /154 own-body admitted /18 closure-complete of1,012 (1.78%)**;80% gap792. [Audited result/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/completion.md). Delta compiled/own/closure:+23/+45/+0;own46 gained/1 lost (`clear_inode`);closure1 gained/1 lost. First stops:**46 newly admitted /132 advanced phase (86 caller args,22 fixed-memory,21 indirect;1 each storage/unit-ABI/binding) /8 regressed**. [Every cause/position](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/first-stop-functions.csv). Scheduler subset:12 logic gains/0 losses; tracing/boot0/0 (separate cohort). Path blockers(overlapping):unchecked `do_no_restart_syscall`909;uncompiled `rep_movs_alternative`890, `delta_to_ns_safe`885, `__d_alloc`883(SC). [Regression owner/input handoff](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T215234Z-result/regression-owner-handoff.csv).
Compiler handoff: U writer pairing admits9/advances3 (original145:3/2); P preserves18 iterator bindings across image IDs. Production deltas pending. [Named frontier/CSV](../../docs/history/wk-runs/wk-compiler-frontier-readback-20261016T0048Z/analysis.md). [Kind correction/SC worklist](../../docs/history/wk-runs/wk-scheduler-kind-split-20261016T0230Z/analysis.md):29 trace dispatchers excluded from logic; own gains unchanged.
