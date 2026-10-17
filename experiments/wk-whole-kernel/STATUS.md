# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,210/20,965** | 16 observed (any wave) | Unmeasured |
| Target kernel/sched | **268/827** | 4 observed (any wave) | Unmeasured |
| VFS core fs/*.c | **97/1,684** | 0 observed (any wave) | Unmeasured |
| BusyBox paths | **142/1,012** | 15 observed (any wave) | Unmeasured |

[RT2210 accepted cohort](../rt-live/image-intake-analysis.md):+18/0 withdrawals;both arms restore all,0 errors.16 observed names;10,912 recursion misses. Instrumented Δ−10..68,646.5ns includes a2/2-sample upper row,not binding cost. New18 individually unobserved. [Scope readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

Per-process plus agent evolution: **2 bounded no-hook function loops**. [Calibration-reuse mmap agent](../eval/agent-evolution/task-agent-reuse/analysis.md):1 KVM/531 checks/six releases;three short tasks skip qualification. Two long episodes save1.222/0.779s against both native neighbors;refused first loses0.311s. Cold load/final retirement included;prior calibration excluded. [Cost-aware predecessor](../eval/agent-evolution/task-agent-payback/analysis.md):two timing gains correctly refuse short horizons after≈5.7s qualification. Older predicate uses a9fee TGID routing;mmap uses4ef task entries. [RT task views](../rt-live/task-views-analysis.md):2 groups/3 exports;interior routing open.

[Matched task-entry cost](../eval/agent-evolution/task-placement/analysis.md):4,464 mappings/35,794 checks;native/compiled policy-plus-mmap medians1.280–1.310/1.320–1.370µs;copy Δ−590..+800ns. [Native-path control](../eval/agent-evolution/native-entry-cost/analysis.md):4 boots/15,892 checks;large-batch query Δ−4.031..−1.441ns,allocation Δ−670..+390ns. Different kernel bundles;isolated dispatch price unmeasured.

[Horizon-aware agent](../eval/agent-evolution/horizon/analysis.md):6/18 kept;short episodes lose14.6–98.2ms despite faster loops,long episodes save175.6–275.1ms. Charging one pilot/copy leaves7.0–164.1ms descriptive savings;preloaded admission excluded. All1,544 checks pass. [Dense continuity](../eval/agent-evolution/switch-continuity-dense/analysis.md):all36 requests retain worker progress;maximum cold/hot/restore gaps0.211/0.214/0.380ms,API restore median220.5ms. Larger1.120ms pre-request tail retained;no machine-wide bound.

Open-boundary whole image: **1,587 own admitted /3,016 compiled /5,248 completed of20,965**;15,717 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

Target **kernel/sched**: frozen scope **646 compiled /323 own /323 complete objects admitted**,235 logic/42 trace-forwarders/44 tracing/2 initstubs. Latest links:+0 logic/0 wrappers. **390 compiled/unlinked:229 rejected /75 not checked /86 admitted.** [Names,contexts,PCs](open-image/wk-open-image-20261017T055349Z/scheduler/analysis.md).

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

Cache bound:**190/200GB**,collector active. Completed builds/raw payloads retired after push/readback;latest payback/reuse raws and six frozen replay inputs retained;only the initial census build remains. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited verifier subprogram cap2048 versus upstream256 remains disclosed and unchanged.
