# Concurrent lookup did not demonstrate survival of an old borrowed path

A lookup occurring during registry removal may correctly return ENOENT. That overlap does not test whether a reader that already borrowed the old object survives retirement.

## What happened

The [preflight01 report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight01-failure-and-deterministic-repair.md), written 2026-07-31, records a failed analysis despite successful update stress: it required successful target resolution inside clear. The writer had already removed the entry before synchronize_rcu. The replacement test held an exact successful borrower, started replacement/clear and released it at grace-period entry. Raw `results/experiments/namei-ext-target-lifetime-preflight/20260801T033358Z-target-lifetime-preflight01/`. Later [preflight10](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight10-kcsan-negative.md) passed scoped normal/KASAN litmus checks but remained negative as a complete matrix.

The [deterministic repair report](https://github.com/eunomia-bpf/ebpfos/blob/2f2e6a1/docs/tmp/2026-07-31-rq3-target-lifetime-preflight01-failure-and-deterministic-repair.md) separates an old borrow from new resolution quantitatively: preflight01 recorded successful RCU resolutions during replacement (198 file, 133 directory), while clear recorded `ENOENT` resolutions (213 file, 134 directory). Those events demonstrate engaged update paths without identifying an old reader surviving removal. The replacement control requires old-object completion and a distinct fresh replacement, or fresh absence after clear. Its event counter orders hold, update entry, grace-period entry, reader release and update exit; clear additionally has its own entry/exit. The [repaired probe source](https://github.com/eunomia-bpf/ebpfos/blob/0908b3f6/experiments/namei_ext_target_lifetime/retirement_litmus.bpf.c) releases the exact armed reader at the writer's `synchronize_rcu()` entry and records deadline or loop-limit failure. It uses a bounded busy hold in test instrumentation. The report explicitly declines to measure grace-period blocking duration. All counts are retained historical report observations; this lane recovered no old raw stream or new run.

## Root cause

The original oracle sampled the wrong interval: new lookup after removal, rather than old borrow across retirement.

## Options and trade-offs

Longer random stress increases sampling chances without fixing the predicate. A deterministic held-reader litmus costs instrumentation and demonstrates one lifetime ordering; stress then explores other schedules. Ignoring ENOENT would lose clear semantics. Holding a reader before caller resumption isolates the retirement ordering but perturbs scheduling and requires two available CPUs; it is not an uninstrumented Linux latency control. The [deterministic repair report](https://github.com/eunomia-bpf/ebpfos/blob/2f2e6a1/docs/tmp/2026-07-31-rq3-target-lifetime-preflight01-failure-and-deterministic-repair.md) pins the reader and writer separately, while the [repaired probe source](https://github.com/eunomia-bpf/ebpfos/blob/0908b3f6/experiments/namei_ext_target_lifetime/retirement_litmus.bpf.c) bounds the hold. Random stress and the controlled hold therefore answer complementary questions, neither exhaustive. No busy-waiting probe becomes part of today’s compiled runtime. The actual compiled source must preserve object references and grace periods under stock rules; neither a litmus nor sanitizer success proves all Linux contexts or performance.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence.

## Notice it early

Identify the borrow, removal, grace period and reference acquisition separately. Include both replacement and clear, plus a fresh lookup after retirement. As the cited report requires, observe the old object’s device, inode and contents as well as the new lookup; a successful lookup of the new object alone cannot establish the old borrower’s lifetime.
