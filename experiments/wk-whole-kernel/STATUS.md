# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,482/20,965** | ≥184 witnessed (any wave) | 1 function: sched_yield 2.21–2.26× syscall; binding unmeasured |
| Target kernel/sched | **286/827** | ≥72 witnessed (any wave) | 1 function: sched_yield 2.21–2.26× syscall; binding unmeasured |
| VFS core fs/*.c | **117/1,684** | ≥14 witnessed (any wave) | Unmeasured |
| BusyBox paths | **150/1,012** | ≥130 witnessed (any wave) | Unmeasured |

[One named union](linked-coverage/analysis.md):RT2,450 +32 distinct scoped lane names;scheduler +14 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,450,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process: **10 task exports/two same-source versions,including real sleeping frames** ([RT](../rt-live/task-sleeping-analysis.md));agent evolution: **2 bounded no-hook loops;2 memory exports**,separate cohort. **PoC8 unaccepted; profile variants stopped** ([five questions and remaining gaps](../eval/agent-evolution/acceptance/analysis.md)). [Latest entry application](ready-entry-round3/analysis.md): **+11 whole-image /+2 VFS /+0 scheduler /+0 BusyBox**,110 entry-byte checks,1 new execution witness. [P-image cold checks](scheduler-bulk-bindings/analysis.md):12 eligible originals already linked;6 context refusals. The827-function strict bulk-binding cut is running;closure/cost/benefit claims remain separate. [Compiler checkpoint](scheduler-bulk-bindings/cut/sched-compile/analysis.md): **814/827**,0 gains/0 losses against the same prior names; compiler-only snapshot.

[Ordinary scheduler calls](sched-call-cost/analysis.md): two unchanged copies,267–271ns versus native117–123ns; **+148–151ns**,5 KVM boots,512,000 separate compiled witnesses. [Matched memory calls](../eval/agent-evolution/task-component-cost/analysis.md) retain native/unchanged/revised inputs,effects,both native neighbors and shams. These measure whole syscalls; isolated binding cost remains unmeasured.

[Switching](sched-switch-progress/analysis.md):5 KVM boots,24/24 active and24/24 sham worker/request cells with complete pairs. Request walls1.355–128.564ms; largest overlapping selected call186.784µs,outside-request tail3.068ms. No global pause bound; the older per-task matrix's185/192 unresolved selections remain. [Usefulness](../eval/agent-evolution/acceptance/episode-costs.csv):24 charged episodes; cold-inclusive short horizons lose2.228/1.044s,long horizons save7.804/4.552s. One kept episode loses330ms; all9 keeps later roll back. These bounded results do not close PoC8's component prerequisite.

Open-boundary whole image: **3,413 own admitted /8,240 compiled /14,528 completed of20,965**;6,437 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

unverified: hint-able 1,981 / not hint-able 2,369 / unknown 477; hint ceiling 1,981 additional (conditional upper bound; later stops censored). [Classification](../../docs/history/wk-runs/wk-open-image-hint-triage-20261017/analysis.md).

Target **kernel/sched**: frozen scope **646 compiled /323 own /323 complete objects admitted**,235 logic/42 trace-forwarders/44 tracing/2 initstubs. Latest cross-lane links:+14 logic/0 trace wrappers. **379 compiled/unlinked:221 rejected /75 not checked /83 admitted.** [Names,contexts,PCs](open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Native argument pointee restriction | 81 | V |
| Admitted; no checked link receipt | 61 | RT |
| Reference size unknown (not checked) | 54 | V |
| Must be referenced/trusted | 35 | U |
| Variable BTF-pointer offset | 16 | V |
| Destination not writable | 11 | V |
| Negative BTF-pointer offset | 10 | V |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 8 | V |
| return_abi: At subprogram exit the register # is not a scalar value (ptr_) | 8 | V |
| Replacement result not scalar/void | 8 | RT |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |
| Dependency not compiled | 0 | P/U/V/SC |

[Whole-image cause-only frontier](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md); [native blocker ranks](open-image/wk-open-image-20261017T055349Z/scheduler/native-targets.csv). Classes retain source/entry contexts and owners; native provisions add no eBPF admission.

BusyBox scoped cut: **931 compiled /185 own /19 closure-complete of1,012**, declared native calls satisfied; goal810 closed. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers:do_no_restart_syscall975;console/semaphore965. [Complete cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). Latest [2-member entry cut](ready-entry-round3/busybox-first-stop-delta.csv):0 new/0 advanced/0 regressed;2 source-versus-entry comparisons not comparable. VFS one-shot: **1,518 compiled /258 own /94 closed of1,684** ([classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)).

Cache bound:**190/200GB**,collector active. Pushed entry/cold sub-builds and older entry-round2 raw retired after readback; latest full scoped raws are scheduler/entry and switch-progress,plus minimal agent replay inputs and the active census. Only census/scoped scheduler builds remain active; no canonical copies. [Coverage: twice daily](../eval/agent-evolution/cadence.md). Inherited2048-subprogram cap versus upstream256 and1,000,000-instruction limit unchanged.
