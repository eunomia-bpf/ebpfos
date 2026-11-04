# Per-component BPF counters changed the measured policy

Adding map lookups and atomic counters to prove policy engagement can materially change the fast path being measured. The resulting throughput describes the instrumented program, not the intended minimal decision function.

## What happened

The [July 26 invalidation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-instrumentation-invalidation.md) retained full-v1, started July 27 at 00:30:55Z and stopped at 02:25:41Z, with 12 completed boots and 113 observations. Both policies updated total and measured-phase counters per pathname component. The report invalidated their timing and removed those maps. Actual cgroup placement, attached program queries and successful selection through a nonexistent physical view path supplied engagement evidence outside the measured lookup work. Raw: `results/experiments/fxmark-rq2/20260726T-rq2-fxmark-full-v1/`. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-implementation.md) records a fresh counter-free matrix; prior observations were not reused as minimal-policy performance.

## Root cause

The timing subject included repeated benchmark-only map operations and atomic updates. The report directly attributes the measurement defect to that added work.

## Options and trade-offs

Counters cheaply reveal actual execution but impose per-component overhead, multiplied by path depth. External semantic and attachment observations require a stronger workload construction but preserve the minimal measured policy. A separate statistics-enabled diagnostic can localize invocation counts while keeping its throughput separate. Stock acceptance of an instrumented policy does not establish Linux equivalence or uninstrumented speed; present comparisons must state exactly which compiled code ran.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires actual observations and rejects unnecessary gates; [design Performance and Measurement](../../docs/design.md) owns same-source native comparison. The retired VFS hook is not today’s component architecture or stock compilation evidence.

## Notice it early

Inspect the actual BPF instructions and maps used during timing. Separate engagement diagnostics from the final performance subject whenever observation adds material work.

## Engagement and cost stay separate in the full linked cohort, October 17

The [EV 339-function ordinary-memory experiment](../../experiments/eval/usefulness/cohort-policy-analysis.md)
uses six ordinary boots without observers and two separate memory-counter boots.
All 338 unrelated source/authority pairs remain identical, but independently
loaded code copies still vary: unlocked four-worker unchanged-copy ratios are
1.130/1.150; a locked four-worker unchanged-copy ratio is 0.7283 despite zero
selected-memory calls. Native locked one-worker cost varies 2,467.837 to
978.502 ns/update between ordinary boots. Retain those controls and do not
credit a memory-policy gain to zero-hit cases or subtract a generic observer
cost. The positive unlocked ratios use only fixed ordinary samples; repeated
post-refusal work is not independent performance replication. The counters
establish bounded execution/guard observations, not uninstrumented cost or a
general application benefit. Raw: `results/ev-eval-20261017-39/`.


The [retained-pool growth/shrink follow-up](../../experiments/eval/usefulness/resize-analysis.md)
observes revised false returns at 1/8 buffers and original true decisions at
32/64, then false again after shrinking. High-map revised/original timing
ratios still span 0.719–1.007; a locked unchanged-copy ratio reaches 1.4806
with zero target calls. These receive no merge-deferral credit. Keep actual
guard/return observations separate from ordinary costs and retain all copy
variation. Heartbeat labels describe only the measured request windows:
`outside-loaded-requests` does not mean outside every publication/control
request. The initial broad label was corrected before publication without
changing samples or rerunning guests. Raw: `results/ev-eval-20261017-41/`.
