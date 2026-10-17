# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,468/20,965** | ≥174 witnessed (any wave) | 1 function: sched_yield 2.21–2.26× syscall; binding unmeasured |
| Target kernel/sched | **286/827** | ≥70 witnessed (any wave) | 1 function: sched_yield 2.21–2.26× syscall; binding unmeasured |
| VFS core fs/*.c | **110/1,684** | ≥13 witnessed (any wave) | Unmeasured |
| BusyBox paths | **149/1,012** | ≥129 witnessed (any wave) | Unmeasured |

[One named union](linked-coverage/analysis.md):RT2,443 +25 distinct scoped lane names;scheduler +14 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,443,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process plus agent evolution: **2 bounded no-hook loops; memory component 2 exports**. **PoC8 unaccepted; profile variants stopped.** [Latest cached-entry cut](ready-entry-round3/analysis.md):**+11 whole-image/+2 VFS/+0 scheduler/+0 BusyBox** versus captured union;11 own/complete entry loads,110 byte checks,1 new sampled execution witness. Seven roots are not checked;13 cold barriers remain. [P-image cold diagnostic](scheduler-bulk-bindings/analysis.md):12 eligible originals already linked elsewhere;6 context refusals retained. The827-function strict bulk-binding cut is running;closure/cost/benefit claims remain separate. [Compiler checkpoint](scheduler-bulk-bindings/cut/sched-compile/analysis.md):814/827,same names as prior strict cut,0 gains/0 losses;compiler-only snapshot.

[Matched component calls](../eval/agent-evolution/task-component-cost/analysis.md):5 KVM/58,640 checks/4,500 mappings/60 releases. Native/original/proposal mmap medians1.270–1.280/1.330/1.340–1.360µs;munmap3.490/2.430–2.550/3.490–3.521µs. Munmap copy/size Δ−75.747..+145.925µs;native-only shams−141.229..+249.611µs. Both native neighbors/tails retained. Whole successful syscalls;isolated binding price unmeasured. [Prior mmap-only](../eval/agent-evolution/task-entry-identical/analysis.md) remains separate.

[Matched scheduler calls](sched-call-cost/analysis.md):5 KVM;two unchanged copies,267–271ns versus native117–123ns;**+148–151ns (2.21–2.26×)**. Shams−0.86..+3.26ns;512,000 separate compiled witnesses. [Switch progress](sched-switch-progress/analysis.md):5 further KVM,24/24 active and24/24 sham worker/request cells contain complete syscall pairs. Active request walls1.355–128.564ms;largest overlapping selected call186.784µs,outside-request tail3.068ms retained. Separate global-entry route;no global pause bound or new names. PoC8 unaccepted;24 charged agent episodes/144 contrasts retained.

Open-boundary whole image: **3,292 own admitted /7,770 compiled /13,824 completed of20,965**;7,141 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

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

[Prior route admitted86](open-image/wk-open-image-20261017T055349Z/scheduler/runtime-routing/analysis.md):40 entry contracts(38 wrappers/2 logic),9 missing sites,6 non-live text,2 attachment refusals;22 emitted/unmeasured. [Cause-only whole-image frontier](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md), [native blockers](open-image/wk-open-image-20261017T055349Z/scheduler/native-targets.csv).

Scoped open boundary BusyBox: **931 compiled /185 own /19 closure-complete of1,012**;native-set calls satisfied. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers:do_no_restart_syscall975;console/semaphore965. Goal810 closed. [Completed scope](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). VFS core one-shot **1,518/258/94 of1,684**;[classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).
Latest scoped BusyBox entry cut(2 members):0 newly entry-admitted/0 advanced/0 regressed;2 source-versus-entry comparisons not comparable(register ABI/logical layout). [First stops](ready-entry-round3/busybox-first-stop-delta.csv).

Cache bound:**190/200GB**,collector active. Pushed entry/cold sub-builds and older entry-round2 raw retired after readback;latest full scoped raws are scheduler/entry and switch-progress,six minimal agent replay files plus active census remain. Only census/scoped scheduler build roots remain active. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited subprogram cap2048 versus upstream256 is unchanged.
