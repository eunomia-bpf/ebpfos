# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,625/20,965** | ≥191 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; prctl 1.02–1.04× syscall; binding unmeasured |
| Target kernel/sched | **287/827** | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | **172/1,684** | ≥15 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | **153/1,012** | ≥133 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,517 +108 distinct scoped lane names;scheduler +15 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,517,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process:**11-export derived view /two process groups**([RT](../rt-live/task-derive-analysis.md));earlier agent demonstrations:**2 bounded loops /2 memory exports**,separate cohort. **PoC8 stopped,unaccepted**([gaps](../eval/agent-evolution/acceptance/analysis.md)). Earlier [entry intake](ready-entry-round7/analysis.md):+2 whole/+2 VFS,20 checked entry words;initial known-object fault remains failed. [Library intake](ready-entry-round6/analysis.md):55 source admissions,52 missing sites/3 argument contracts,0 new links.

[Fresh application agent loop](../eval/sqlite-agent-loop/analysis.md):**scan batches6.7–7.7% faster than native;lookup22.9–25.0× slower**. One memory component/two workloads,10 successful boots,274,752 checked queries,864 compiled hits/432 eligible inputs,16 graphs retire. **4/4 priced trials reject**:7.99–17.44s qualification versus0–0.672s projected credit;all256 remaining batches run native. Selection/rollback medians17.316/8.176µs,largest rollback1.849ms;global pause unmeasured. New names0. The3–4 target goal remains open:prior [pipe/exec bodies](../eval/application-evolution/analysis.md)admit,but task publication refuses ENOENT. RT's separate [conflicting SQLite policies](../rt-live/policy-conflict/analysis.md)beat the finite global catalogue5.58%/6.35%.

[New pipe/exec application trials](../eval/pipe-exec-global/analysis.md):**8 KVM boots/984 checked jobs;4/4 priced decisions reject**. Exec actually enters404 times in counted app windows;proposed/native0.981×/1.004×,no repeatable5% gain. Unchanged prctl1.018–1.039×native;global activation/restoration medians1.404/31.088ms,not a pause bound. Pipe target is inlined into its caller:zero compiled hits,timings are controls. New names/witnesses0;global scope,per-process pipe/exec binding remains ENOENT. Prior [sched costs](sched-call-cost/analysis.md):+148–151ns;[specialization](../eval/loaded-scalar-specialization/analysis.md):no reproducible chrt gain;[switch progress](sched-switch-progress/analysis.md):largest observed overlapping call186.784µs. Binding-only cost/global pause remain unmeasured.

Open-boundary whole image: **4,096 own admitted /10,225 compiled /19,136 completed of20,965**;1,829 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

[Targeted caller repair](caller-input-replay/analysis.md):**+26 own/full-load admissions of106**,79 later body rejections/1 unchecked;**+3 checked links (+1 VFS)**,0 new execution witnesses/cost unmeasured;23 entry refusals retained. Scoped10 BusyBox paths:0 newly admitted,10 past user-address caller,0 regressed. Original source contracts retained;204 cached verdicts/8 fresh loads.

[Unused image-variant ABI](entry-abi-refresh/analysis.md):**+5 checked links (+1 VFS core)** from8 unchanged,callee-free admitted source units;3 missing entry sites. 50 entry-word checks/normal and forced restoration pass;0 new execution witnesses,cost/application benefit unmeasured.

unverified: hint-able 2,619 / not hint-able 3,159 / unknown 351; hint ceiling 2,619 additional (conditional upper bound; later stops censored). [Classification](../../docs/history/wk-runs/wk-open-image-hint-triage-20261017/analysis.md).

Target **kernel/sched**: strict827-function cut **814 compiled /366 own /82 closure-complete**,declared native boundary satisfied. [Actual counts/kinds/delta](scheduler-bulk-bindings/analysis.md). Own gain/loss:21/1 logic,0/0 trace wrappers (compiler/image changed). **527 compiled/unlinked:330 rejected /87 not checked /110 admitted.** [Current source/entry causes](scheduler-bulk-bindings/gap/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Native argument pointee restriction | 88 | P / V |
| Admitted; no checked link receipt | 83 | RT |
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

BusyBox scoped cut: **931 compiled /185 own /19 closure-complete of1,012**, declared native calls satisfied; goal810 closed. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers:do_no_restart_syscall975;console/semaphore965. [Complete cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). Latest [1-member entry cut](ready-entry-round5/busybox-first-stop-delta.csv):0 new links;0 causal source-stop gains/advances/regressions,1 source-versus-entry comparison not comparable. VFS one-shot: **1,518 compiled /258 own /94 closed of1,684** ([classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)).

Cache bound:**190/200GB**,collector active. Latest scoped raws:pipe/exec,entry-ABI and pending retirement caller-input,plus active census/minimal borrowed replay inputs. [Published build/older SQLite raw retired](entry-abi-refresh/retirement.csv):189,255,680 allocated bytes;30 old/13 current primary tables replay. Census and pipe/exec builds active;canonical inputs stay in place. [Coverage cadence:twice daily](../eval/agent-evolution/cadence.md). Inherited subprogram cap2048 versus upstream256 unchanged.
