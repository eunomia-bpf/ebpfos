# A fixed update quota ignored grace-period and sanitizer cost

A large operation quota can make a correctness experiment impractical when each update waits for an RCU grace period and the sanitizer slows execution. A timeout then reflects the protocol’s cost assumption rather than the OS property under test.

## What happened

The [July 30 lifetime plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq3-concurrent-target-lifetime-plan-review.md) rejected requiring 25,000 updates in every boot: each replacement/clear called synchronize_rcu, and strict KCSAN cost had not been accounted for. The repair used fixed durations, minimum completed work, boot timeouts and explicit watchpoint engagement. This was a reviewed feasibility defect, not an executed 25,000-update timeout. The later [preflight07 report](https://github.com/eunomia-bpf/ebpfos/blob/cd21c298/docs/tmp/2026-07-31-rq3-target-lifetime-preflight07-bounded-history-repair.md) exposed the separate capture-volume problem and split bounded complete histories from aggregate timed stress; that failure has its own [lesson](unbounded-evidence-capture.md).

## Root cause

The required count ignored the cost and scheduling dependencies of the operation being repeated. The review directly identifies per-update grace periods and strict detector overhead; no universal duration per grace period was measured.

## Options and trade-offs

A fixed count gives exact history size but needs a realistic deadline for the actual synchronization and instrumentation. Fixed-duration stress bounds time and needs minimum engagement, while its operation counts remain observations rather than equal work. A small complete bounded history plus separate timed stress preserves ordering checks without recording unlimited events, at greater runner effort. Removing real grace-period waits would change Linux lifetime semantics. Raising verifier budgets is unrelated; this protocol repair supplies no performance gain or race-freedom proof.

## Decision and rule location

The historical quota was replaced and then refined into separate history/stress phases. [Design Measurement and P4/P5](../../docs/design.md) owns actual work and ordering; [AGENTS.md Execution evidence](../../AGENTS.md) keeps bounded checks within their scope. The retired experiment’s strict KCSAN result remained negative, as recorded in [sanitizer attribution](sanitizer-window-versus-report-attribution.md).

## Notice it early

Estimate the cost of blocking synchronization under the chosen debug configuration before setting quotas. Record completed work and detector engagement independently of elapsed time, and distinguish infeasible protocol from an observed lifetime failure.
