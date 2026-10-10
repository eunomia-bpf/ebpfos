# An uncollected counter was emitted as zero

A default zero after an early failure is not a measured counter value. Printing it in a before/after window can suggest a decrease or successful absence of activity that was never observed.

## What happened

The August 7 [Spindle preflight04 failure](https://github.com/eunomia-bpf/ebpfos/blob/b7aace3d/docs/tmp/2026-08-07-spindle-rq2-preflight04-failure.md) records fstatat finding the supposedly withdrawn path. The runner returned before collecting the post-withdrawal counter and emitted after=0. The report explicitly rejects interpreting that zero as a decrease. The [explicit-HIDE repair](https://github.com/eunomia-bpf/ebpfos/blob/2483ad45/docs/tmp/2026-08-07-spindle-rq2-explicit-hide-repair.md) collected post-withdrawal counters even when behavior failed. Raw: results/experiments/spindle-staging-rq2-preflight/20260808T081532Z-w6-rq2-preflight04/.

## Root cause

An initialized numeric field was serialized after control flow skipped its measurement. The raw representation did not distinguish unavailable data from an observed zero.

## Options and trade-offs

Capture the counter on relevant failure paths, with small diagnostic effort outside timing. If capture itself fails, represent it as unavailable with its status. A sentinel numeric value requires consumers to preserve that distinction; silently retaining zero invents an observation. Accurate counters localize mechanism engagement but do not prove Linux fidelity or stock admission, and changing error-path collection supplies no speed result.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own matched work and raw failure scope. The historical runner retained post-failure counter observations; failed semantic results still vetoed timing.

## Notice it early

Inject a failure before every snapshot and inspect raw fields. Require an explicit observed/unavailable distinction before computing deltas or interpreting zero activity.
