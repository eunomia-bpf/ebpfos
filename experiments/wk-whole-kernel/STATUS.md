# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,375/20,965** | ≥162 witnessed (any wave) | Unmeasured |
| Target kernel/sched | **274/827** | ≥67 witnessed (any wave) | Unmeasured |
| VFS core fs/*.c | **97/1,684** | ≥12 witnessed (any wave) | Unmeasured |
| BusyBox paths | **145/1,012** | ≥125 witnessed (any wave) | Unmeasured |

[One named union](linked-coverage/analysis.md):RT2,337 +38 distinct scoped lane names;scheduler +6 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,337,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process plus agent evolution: **2 bounded no-hook loops; memory component 2 exports**. [Profile-size measurement](../eval/agent-evolution/task-agent-profile-size/analysis.md):6 KVM/2,004 checks/12 releases;probe960 mmap+960 munmap compiled hits. Primary64-unit profiles9.9–11.0ms versus4096-unit216–345ms;all charged sums negative:short **−0.324/−0.237s**,full **−0.468/−0.302s**. Actual N→L shift control misses196,800 later retrying units. Profile/optional compose-transfer/admit/episode/retire charged;tools/startup/common setup excluded. [Prior preflight](../eval/agent-evolution/task-agent-preflight/analysis.md) avoids two compilations/24 loads;[cold-inclusive horizons](../eval/agent-evolution/task-agent-cold-horizon/analysis.md):short−2.228/−1.044s,long+7.804/+4.552s;one kept episode loses330ms. No future-profit or causal claim.

[Matched component calls](../eval/agent-evolution/task-component-cost/analysis.md):5 KVM/58,640 checks/4,500 mappings/60 releases. Native/original/proposal mmap medians1.270–1.280/1.330/1.340–1.360µs;munmap3.490/2.430–2.550/3.490–3.521µs. Munmap copy/size Δ−75.747..+145.925µs;native-only shams−141.229..+249.611µs. Both native neighbors/tails retained. Whole successful syscalls;isolated binding price unmeasured. [Prior mmap-only](../eval/agent-evolution/task-entry-identical/analysis.md) remains separate.

[Five-question PoC8 readback](../eval/agent-evolution/acceptance/analysis.md):24 charged episodes/144 signed call contrasts reconciled;seven host controls pass. Binding cost/global pause remain open;no new execution credit.

[Horizon-aware agent](../eval/agent-evolution/horizon/analysis.md):6/18 kept;short episodes lose14.6–98.2ms despite faster loops,long episodes save175.6–275.1ms. Charging one pilot/copy leaves7.0–164.1ms descriptive savings;preloaded admission excluded. All1,544 checks pass. [Mmap observer controls](../eval/agent-evolution/task-switch-matrix/analysis.md):8 KVM/3,100 checks/416,255 pairs. Cadence5.2–5.4µs unpaced versus20.051µs paced;complete pairs7/192 selections,15/16 lifecycle windows. Full198.295ms gap occurs in a separate-file native baseline. [Prior41ms gap](../eval/agent-evolution/task-switch-continuity/analysis.md) retained;no pause bound or causal overhead claim.

Open-boundary whole image: **2,536 own admitted /5,388 compiled /9,728 completed of20,965**;11,237 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

Target **kernel/sched**: frozen scope **646 compiled /323 own /323 complete objects admitted**,235 logic/42 trace-forwarders/44 tracing/2 initstubs. Latest cross-lane links:+6 logic/0 trace wrappers. **384 compiled/unlinked:226 rejected /75 not checked /83 admitted.** [Names,contexts,PCs](open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Admitted; no checked link receipt | 83 | RT |
| Native argument pointee restriction | 81 | V |
| Reference size unknown (not checked) | 54 | V |
| Must be referenced/trusted | 36 | U |
| Variable BTF-pointer offset | 16 | V |
| Destination not writable | 11 | V |
| Negative BTF-pointer offset | 10 | V |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |
| Dependency not compiled | 0 | P/U/V/SC |

[Prior route admitted86](open-image/wk-open-image-20261017T055349Z/scheduler/runtime-routing/analysis.md):40 entry contracts(38 wrappers/2 logic),9 missing sites,6 non-live text,2 attachment refusals;22 emitted/unmeasured. [Cause-only whole-image frontier](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md), [native blockers](open-image/wk-open-image-20261017T055349Z/scheduler/native-targets.csv).

Scoped open boundary BusyBox: **931 compiled /185 own /19 closure-complete of1,012**;native-set calls satisfied. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers:do_no_restart_syscall975;console/semaphore965. Goal810 closed. [Completed scope](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). VFS core one-shot **1,518/258/94 of1,684**;[classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

Cache bound:**190/200GB**,collector active. Completed builds/raw payloads retired after push/readback;latest preflight/profile-size raws and six frozen replay inputs retained;only the initial census build remains. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited verifier subprogram cap2048 versus upstream256 remains disclosed and unchanged.
