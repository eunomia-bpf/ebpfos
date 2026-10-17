# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place (lane union) | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,366/20,965** | ≥160 witnessed (any wave) | Unmeasured |
| Target kernel/sched | **271/827** | ≥66 witnessed (any wave) | Unmeasured |
| VFS core fs/*.c | **97/1,684** | ≥12 witnessed (any wave) | Unmeasured |
| BusyBox paths | **144/1,012** | ≥124 witnessed (any wave) | Unmeasured |

[One named union](linked-coverage/analysis.md):RT2,331 +35 distinct scoped lane names;scheduler +3 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,331,not the union. U/P individual hits unmeasured;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process plus agent evolution: **2 bounded no-hook function loops**. [Shared-mm episodes](../eval/agent-evolution/task-agent-shared-mm/analysis.md):2 KVM/2,620 checks/12 releases;5 keeps later roll back,2/6 positive charged episodes;forward +1.323s,reversed −0.651s against faster native neighbors. Native control shares actual mm;distinct PIDs/groups remain checked. [Earlier separate-mm episodes](../eval/agent-evolution/task-agent-episode/analysis.md):5/6 positive. Cold/qualification/monitor/restore/retirement charged;composition/startup/common setup excluded. Local gates do not establish future profit. Predicate:a9fee TGID routing;mmap:4ef task entries. [RT task views](../rt-live/task-views-analysis.md):2 groups/3 exports;interior routing open.

[Identical-input task-entry cost](../eval/agent-evolution/task-entry-identical/analysis.md):4 KVM/44,748 checks/4,464 mappings/24 releases;native/original/proposal medians1.241–1.250/1.330/1.310–1.330µs. Signed copy/size Δ−550..+625ns;native-only shams−500..+524.5ns. [Policy-plus-mmap](../eval/agent-evolution/task-placement/analysis.md) and [native-path controls](../eval/agent-evolution/native-entry-cost/analysis.md) remain separate. Whole syscall;isolated dispatch price unmeasured.

[Horizon-aware agent](../eval/agent-evolution/horizon/analysis.md):6/18 kept;short episodes lose14.6–98.2ms despite faster loops,long episodes save175.6–275.1ms. Charging one pilot/copy leaves7.0–164.1ms descriptive savings;preloaded admission excluded. All1,544 checks pass. [Mmap observer controls](../eval/agent-evolution/task-switch-matrix/analysis.md):8 KVM/3,100 checks/416,255 pairs. Cadence5.2–5.4µs unpaced versus20.051µs paced;complete pairs7/192 selections,15/16 lifecycle windows. Full198.295ms gap occurs in a separate-file native baseline. [Prior41ms gap](../eval/agent-evolution/task-switch-continuity/analysis.md) retained;no pause bound or causal overhead claim.

Open-boundary whole image: **2,041 own admitted /4,115 compiled /7,040 completed of20,965**;13,925 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

Target **kernel/sched**: frozen scope **646 compiled /323 own /323 complete objects admitted**,235 logic/42 trace-forwarders/44 tracing/2 initstubs. Latest cross-lane links:+3 logic/0 trace wrappers. **390 compiled/unlinked:229 rejected /75 not checked /86 admitted.** [Names,contexts,PCs](open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Native argument pointee restriction | 81 | V |
| Reference size unknown (not checked) | 54 | V |
| Must be referenced/trusted | 39 | U/V |
| Variable BTF-pointer offset | 16 | V |
| Destination not writable | 11 | V |
| Negative BTF-pointer offset | 10 | V |
| Dependency not compiled | 0 | P/U/V/SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Route admitted86](open-image/wk-open-image-20261017T055349Z/scheduler/runtime-routing/analysis.md):40 entry contracts(38 wrappers/2 logic),9 missing sites,6 non-live text,2 attachment refusals;22 emitted/unmeasured. [Cause-only whole-image frontier](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md), [native blockers](open-image/wk-open-image-20261017T055349Z/scheduler/native-targets.csv).

Scoped open boundary BusyBox: **931 compiled /185 own /19 closure-complete of1,012**;native-set calls satisfied. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers:do_no_restart_syscall975;console/semaphore965. Goal810 closed. [Completed scope](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). VFS core one-shot **1,518/258/94 of1,684**;[classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

Cache bound:**190/200GB**,collector active. Completed builds/raw payloads retired after push/readback;latest task-continuity/matrix raws and six frozen replay inputs retained;only the initial census build remains. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited verifier subprogram cap2048 versus upstream256 remains disclosed and unchanged.
