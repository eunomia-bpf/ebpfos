# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Whole image | **2,155/20,965** | 16 observed (any wave) | Unmeasured |
| Target kernel/sched | **268/827** | 4 observed (any wave) | Unmeasured |
| VFS core fs/*.c | **97/1,684** | 0 observed (any wave) | Unmeasured |
| BusyBox paths | **142/1,012** | 15 observed (any wave) | Unmeasured |

[RT2155 accepted cohort](../rt-live/image-intake-analysis.md):18 additions/8 withdrawals since2145;both arms restore all,0 errors. Earlier2164 is diagnostic after native-text refusals.16 observed names;10,488 recursion misses. Instrumented Δ0..45,210.5ns includes a2/2-sample upper row,not binding cost. [Scope readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

Per-process plus agent evolution: **1 bounded no-hook loop /2 processes /1 selected**. The ordinary memory predicate's candidate is kept under a4-VMA budget and rolled back under budget2. [Five questions/KVM data](../eval/agent-evolution/analysis.md). [Four-boot reversed-order control](../eval/agent-evolution/order-control/analysis.md):both compiled schedules keep;594 checks pass. [Pressure controls](../eval/agent-evolution/pressure/analysis.md):8,832 pairs complete;extra8 VMAs triggers rollback. The9fee-image route adds a typed TGID selector;general routing and per-call cost remain open.

[PoC8 cost controls](../eval/agent-evolution/call-cost-control/analysis.md):ordinary `mprotect` native/plain/routed1.610/1.710/1.700µs and1.600/1.690/1.670µs. Copy contrasts−150..+130ns;isolated predicate/selector price unresolved.

[Horizon-aware agent](../eval/agent-evolution/horizon/analysis.md):6/18 kept;short episodes lose14.6–98.2ms despite faster loops,long episodes save175.6–275.1ms. Charging one pilot/copy leaves7.0–164.1ms descriptive savings;preloaded admission excluded. All1,544 checks pass. [Dense continuity](../eval/agent-evolution/switch-continuity-dense/analysis.md):all36 requests retain worker progress;maximum cold/hot/restore gaps0.211/0.214/0.380ms,API restore median220.5ms. Larger1.120ms pre-request tail retained;no machine-wide bound.

Open-boundary whole image: **1,192 own admitted /2,208 compiled /4,032 completed of20,965**;16,933 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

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

Cache bound:**190/200GB**,collector active. Completed builds/raw payloads retired after push/readback;latest call-cost/horizon raws and three frozen foundation inputs retained;only the initial census build remains. No canonical copies. [Coverage cadence: twice daily](../eval/agent-evolution/cadence.md). Inherited verifier subprogram cap2048 versus upstream256 remains disclosed and unchanged.
