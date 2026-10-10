# Per-component BPF counters changed the measured policy

Adding map lookups and atomic counters to prove policy engagement can materially change the fast path being measured. The resulting throughput describes the instrumented program, not the intended minimal decision function.

## What happened

The [July 26 invalidation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-instrumentation-invalidation.md) retained full-v1, started July 27 at 00:30:55Z and stopped at 02:25:41Z, with 12 completed boots and 113 observations. Both policies updated total and measured-phase counters per pathname component. The report invalidated their timing and removed those maps. Actual cgroup placement, attached program queries and successful selection through a nonexistent physical view path supplied engagement evidence outside the measured lookup work. Raw: `results/experiments/fxmark-rq2/20260726T-rq2-fxmark-full-v1/`. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-rq2-fxmark-implementation.md) records a fresh counter-free matrix; prior observations were not reused as minimal-policy performance.

## Root cause

The timing subject included repeated benchmark-only map operations and atomic updates. The report directly attributes the measurement defect to that added work.

## Options and trade-offs

Counters cheaply reveal actual execution but impose per-component overhead, multiplied by path depth. External semantic and attachment observations require a stronger workload construction but preserve the minimal measured policy. A separate statistics-enabled diagnostic can localize invocation counts while keeping its throughput separate. Stock acceptance of an instrumented policy does not establish Linux equivalence or uninstrumented speed; present comparisons must state exactly which compiled code ran.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires actual observations and rejects unnecessary gates; [design Performance and Measurement](../design.md) owns same-source native comparison. The retired VFS hook is not today’s component architecture or stock compilation evidence.

## Notice it early

Inspect the actual BPF instructions and maps used during timing. Separate engagement diagnostics from the final performance subject whenever observation adds material work.
