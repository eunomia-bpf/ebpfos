# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,536/20,965** | ≥185 witnessed (any wave) | 1 function: sched_yield 2.21–2.26× syscall; binding unmeasured |
| Target kernel/sched | **286/827** | ≥72 witnessed (any wave) | 1 function: sched_yield 2.21–2.26× syscall; binding unmeasured |
| VFS core fs/*.c | **164/1,684** | ≥15 witnessed (any wave) | Unmeasured |
| BusyBox paths | **151/1,012** | ≥131 witnessed (any wave) | Unmeasured |

[One named union](linked-coverage/analysis.md):RT2,462 +74 distinct scoped lane names;scheduler +14 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,462,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process: **10 task exports/two same-source versions,including real sleeping frames** ([RT](../rt-live/task-sleeping-analysis.md));agent evolution: **2 bounded no-hook loops;2 memory exports**,separate cohort. **PoC8 unaccepted; profile variants stopped** ([five questions and remaining gaps](../eval/agent-evolution/acceptance/analysis.md)). [Latest entry application](ready-entry-round4/analysis.md): **+54 whole-image /+47 VFS /+0 scheduler /+1 BusyBox**,540 entry-byte checks,0 new individual witnesses. [P-image cold checks](scheduler-bulk-bindings/analysis.md):12 eligible originals already linked;6 context refusals. The strict bulk-binding cut is complete;its native-boundary closure,cost and benefit scopes remain separate. [Compiler checkpoint](scheduler-bulk-bindings/cut/sched-compile/analysis.md): **814/827**,0 gains/0 losses against the same prior names; compiler-only snapshot.

[Ordinary scheduler calls](sched-call-cost/analysis.md): two unchanged copies,267–271ns versus native117–123ns; **+148–151ns**,5 KVM boots,512,000 separate compiled witnesses. [Matched memory calls](../eval/agent-evolution/task-component-cost/analysis.md) retain native/unchanged/revised inputs,effects,both native neighbors and shams. These measure whole syscalls; isolated binding cost remains unmeasured.

[Switching](sched-switch-progress/analysis.md):5 KVM boots,24/24 active and24/24 sham worker/request cells with complete pairs. Request walls1.355–128.564ms; largest overlapping selected call186.784µs,outside-request tail3.068ms. No global pause bound; the older per-task matrix's185/192 unresolved selections remain. [Usefulness](../eval/agent-evolution/acceptance/episode-costs.csv):24 charged episodes; cold-inclusive short horizons lose2.228/1.044s,long horizons save7.804/4.552s. One kept episode loses330ms; all9 keeps later roll back. These bounded results do not close PoC8's component prerequisite.

Open-boundary whole image: **3,480 own admitted /8,503 compiled /15,040 completed of20,965**;5,925 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

unverified: hint-able 2,078 / not hint-able 2,441 / unknown 504; hint ceiling 2,078 additional (conditional upper bound; later stops censored). [Classification](../../docs/history/wk-runs/wk-open-image-hint-triage-20261017/analysis.md).

Target **kernel/sched**: strict827-function cut **814 compiled /366 own /82 closure-complete**,declared native boundary satisfied. [Actual counts/kinds/delta](scheduler-bulk-bindings/analysis.md). Own gain/loss:21/1 logic,0/0 trace wrappers (compiler/image changed). **528 compiled/unlinked:330 rejected /87 not checked /111 admitted.** [Current source/entry causes](scheduler-bulk-bindings/gap/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Native argument pointee restriction | 88 | P / V |
| Admitted; no checked link receipt | 86 | RT |
| Reference size unknown (not checked) | 57 | P / V |
| Must be referenced/trusted | 34 | U / V |
| btf_metadata: pointer store: stored value is not a BTF pointer | 19 | U / V |
| Variable BTF-pointer offset | 19 | U / V |
| Destination not writable | 18 | U / V |
| pointer_provenance: # invalid mem access 'scalar' | 18 | U / V |
| Dependency not compiled | 6 | P / U / V / SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Whole-image cause-only frontier](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md); [native blocker ranks](open-image/wk-open-image-20261017T055349Z/scheduler/native-targets.csv). Classes retain source/entry contexts and owners; native provisions add no eBPF admission.

BusyBox scoped cut: **931 compiled /185 own /19 closure-complete of1,012**, declared native calls satisfied; goal810 closed. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers:do_no_restart_syscall975;console/semaphore965. [Complete cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). Latest [8-member entry cut](ready-entry-round4/busybox-first-stop-delta.csv):1 new checked link(sync_lazytime);0 causal source-stop gains/advances/regressions,8 source-versus-entry comparisons not comparable. VFS one-shot: **1,518 compiled /258 own /94 closed of1,684** ([classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)).

Cache bound:**190/200GB**,collector active. Pushed entry build,duplicate final artifacts and older progress raw retired after readback(453,197,824 allocated file bytes). Latest two full scoped raws:entry-round4 and scheduler/entry-round3,plus active census/minimal frozen replay inputs. Only census build active. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited subprogram cap2048 versus upstream256 is unchanged.
