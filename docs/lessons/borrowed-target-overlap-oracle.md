# Concurrent lookup did not demonstrate survival of an old borrowed path

A lookup occurring during registry removal may correctly return ENOENT. That overlap does not test whether a reader that already borrowed the old object survives retirement.

## What happened

The [preflight01 report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight01-failure-and-deterministic-repair.md), written 2026-07-31, records a failed analysis despite successful update stress: it required successful target resolution inside clear. The writer had already removed the entry before synchronize_rcu. The replacement test held an exact successful borrower, started replacement/clear and released it at grace-period entry. Raw `results/experiments/namei-ext-target-lifetime-preflight/20260801T033358Z-target-lifetime-preflight01/`. Later [preflight10](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight10-kcsan-negative.md) passed scoped normal/KASAN litmus checks but remained negative as a complete matrix.

## Root cause

The original oracle sampled the wrong interval: new lookup after removal, rather than old borrow across retirement.

## Options and trade-offs

Longer random stress increases sampling chances without fixing the predicate. A deterministic held-reader litmus costs instrumentation and demonstrates one lifetime ordering; stress then explores other schedules. Ignoring ENOENT would lose clear semantics. The actual compiled source must preserve object references and grace periods under stock rules; neither a litmus nor sanitizer success proves all Linux contexts or performance.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence.

## Notice it early

Identify the borrow, removal, grace period and reference acquisition separately. Include both replacement and clear, plus a fresh lookup after retirement.
