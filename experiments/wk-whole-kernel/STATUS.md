# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,576/20,965** | ≥190 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| Target kernel/sched | **286/827** | ≥72 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | **166/1,684** | ≥15 witnessed (any wave) | Unmeasured |
| BusyBox paths | **153/1,012** | ≥133 witnessed (any wave) | Unmeasured |

[One named union](linked-coverage/analysis.md):RT2,484 +92 distinct scoped lane names;scheduler +14 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,484,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process: **11-export derived view /two process groups** ([RT](../rt-live/task-derive-analysis.md));agent evolution:**2 bounded no-hook loops /2 memory exports**,separate cohort. **PoC8 attempt stopped,unaccepted;profile variants stopped** ([questions/gaps](../eval/agent-evolution/acceptance/analysis.md)). Latest [entry application](ready-entry-round7/analysis.md):**+2 whole /+2 VFS-core /+0 scheduler /+0 BusyBox**,20 entry-byte checks,0 new execution witnesses. The initial known-object fault remains failed;the shared wrapper now passes RT's existing exact-object failure ledger. A separate retry admits/links/restores2 of37 runtime offers;64 source-full admissions,38 emitted,1 exact failed object withheld. Five actual boots including the failed attempt. [Library/memory intake](ready-entry-round6/analysis.md):55 full admissions stop at52 missing sites/3 argument contracts;0 new links.

[Ordinary scheduler calls](sched-call-cost/analysis.md): two unchanged copies,267–271ns versus native117–123ns; **+148–151ns**,5 KVM boots,512,000 separate compiled witnesses. [Matched memory calls](../eval/agent-evolution/task-component-cost/analysis.md) retain native/unchanged/revised inputs,effects,both native neighbors and shams. These measure whole syscalls; isolated binding cost remains unmeasured.

[Switching](sched-switch-progress/analysis.md):5 KVM boots,24/24 active and24/24 sham worker/request cells with complete pairs. Request walls1.355–128.564ms;largest overlapping selected call186.784µs,outside-request tail3.068ms. No global pause bound;older per-task185/192 unresolved selections remain. [Agent usefulness](../eval/agent-evolution/acceptance/episode-costs.csv):24 charged episodes;short horizons lose2.228/1.044s,long horizons save7.804/4.552s;one keep loses330ms,all9 later roll back. Separate [crypto workload](../eval/crypto-continuation/analysis.md):unlocked64B pairs46.1–54.9% cheaper;locked loops0 predicate calls. Two fixed ordinary pairs;not kernel-call cost or closed-component proof.

[Application evolution](../eval/application-evolution/analysis.md):3 already-linked targets,14 KVM boots,720+4 correct jobs. Mmap:2/2 priced rounds reject;SQLite revised/near-native1.113/1.002,0 eligible hints. Pipe/exec original+specialized bodies verify,but4 task publications refuse(non-syscall exports). Pair cost(native/original/revised):4.165 /4.066–4.292 /4.966–5.201µs;self-selection12.271–15.020µs,global pause unmeasured. New names0. Prior [native sort fault](../eval/task-applications/analysis.md) remains failed. Separate [RT SQLite policies](../rt-live/policy-conflict/analysis.md):5.58%/6.35% pair gain versus best measured global choice.

[Hot-path specialization/costs](../eval/loaded-scalar-specialization/analysis.md):priority_max,5 boots(1 failed calibration),6,000 real chrt invocations/20M syscalls/560 checks pass. Counted-only:1,001,828 compiled entries,0 peer/native-phase hits;6 graphs retire. Shorter hot path11→5 instructions gives **no reproducible native-relative app gain**;unchanged syscall0.99–1.70×(unstable),selection/restore10.530–679.935µs,global pause unmeasured. Coverage delta0;3–4 useful memory/file/exec targets remain open.

Open-boundary whole image: **3,823 own admitted /9,375 compiled /17,216 completed of20,965**;3,749 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

unverified: hint-able 2,294 / not hint-able 2,684 / unknown 554; hint ceiling 2,294 additional (conditional upper bound; later stops censored). [Classification](../../docs/history/wk-runs/wk-open-image-hint-triage-20261017/analysis.md).

Target **kernel/sched**: strict827-function cut **814 compiled /366 own /82 closure-complete**,declared native boundary satisfied. [Actual counts/kinds/delta](scheduler-bulk-bindings/analysis.md). Own gain/loss:21/1 logic,0/0 trace wrappers (compiler/image changed). **528 compiled/unlinked:330 rejected /87 not checked /111 admitted.** [Current source/entry causes](scheduler-bulk-bindings/gap/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Native argument pointee restriction | 88 | P / V |
| Admitted; no checked link receipt | 84 | RT |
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

Cache bound:**190/200GB**,collector active. Latest two full scoped raws:loaded-scalar/application-evolution,plus active census/minimal borrowed replay inputs. [Published scalar build and older round7 raw removed](../eval/loaded-scalar-specialization/retirement.csv):42,008,576 allocated regular-file bytes;16 tables and archived/default10-method compiler controls pass after retirement. Only census build active;no canonical copies. [Coverage cadence:twice daily](../eval/agent-evolution/cadence.md). Inherited subprogram cap2048 versus upstream256 unchanged.
