# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,394/20,965** | ≥164 witnessed (any wave) | Unmeasured |
| Target kernel/sched | **275/827** | ≥68 witnessed (any wave) | Unmeasured |
| VFS core fs/*.c | **97/1,684** | ≥12 witnessed (any wave) | Unmeasured |
| BusyBox paths | **146/1,012** | ≥126 witnessed (any wave) | Unmeasured |

[One named union](linked-coverage/analysis.md):RT2,391 +3 distinct scoped lane names;scheduler +3 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,391,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process plus agent evolution: **2 bounded no-hook loops; memory component 2 exports**. **PoC8 remains unaccepted; profile variants stopped.** [Latest application](callee-closure/analysis.md):kernel/events`perf_sched_delayed`links/restores in normal/failure KVM,10 matched entry-byte checks;also RT batch24,counted once. Hits/cost unmeasured. Independent credential closure:4 compiled/3 own admitted/**0 complete-load/0 closure/0 links**. Real`cap_capable`does not discharge caller RCU lifetime(PC121/111,U);its own native trace call refuses the pointee contract(PC73,V). Five KVM boots retain both cuts. Six host union controls pass;runtime stops now follow measured-run order. [Prior timer gain](ready-scheduler/analysis.md) remains source scoped.

[Matched component calls](../eval/agent-evolution/task-component-cost/analysis.md):5 KVM/58,640 checks/4,500 mappings/60 releases. Native/original/proposal mmap medians1.270–1.280/1.330/1.340–1.360µs;munmap3.490/2.430–2.550/3.490–3.521µs. Munmap copy/size Δ−75.747..+145.925µs;native-only shams−141.229..+249.611µs. Both native neighbors/tails retained. Whole successful syscalls;isolated binding price unmeasured. [Prior mmap-only](../eval/agent-evolution/task-entry-identical/analysis.md) remains separate.

[Five-question PoC8 readback](../eval/agent-evolution/acceptance/analysis.md):24 charged episodes/144 signed call contrasts reconciled;seven host controls pass. Binding cost/global pause remain open;no new execution credit.

Open-boundary whole image: **2,807 own admitted /6,052 compiled /11,136 completed of20,965**;9,829 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

Target **kernel/sched**: frozen scope **646 compiled /323 own /323 complete objects admitted**,235 logic/42 trace-forwarders/44 tracing/2 initstubs. Latest cross-lane links:+3 logic/0 trace wrappers. **383 compiled/unlinked:225 rejected /75 not checked /83 admitted.** [Names,contexts,PCs](open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Native argument pointee restriction | 81 | V |
| Admitted; no checked link receipt | 72 | RT |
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
Latest scoped BusyBox stop(`cap_capable`only):0 newly admitted,1 advanced(fixed-memory authority@10→native pointee@73),0 regressed;entry recipes differ. [Comparison](callee-closure/busybox-first-stop-delta.csv).

Cache bound:**190/200GB**,collector active. Completed builds/raw payloads retired after push/readback;latest import-repair/callee-closure raws and six frozen replay inputs retained;only the active census build remains. Plain load artifacts are compressed and replayable. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited verifier subprogram cap2048 versus upstream256 remains disclosed and unchanged.
