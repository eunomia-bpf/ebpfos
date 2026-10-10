# The analyzer required states the workload never forced readers to see

A finite history can be complete and correct yet miss the state classes needed by its experiment. An offline breadth assertion cannot create those observations after the writer has moved on.

## What happened

The [2026-07-31 preflight08 report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight08-selection-coverage-failure.md) records zero runner failures and complete traces, but both readers saw only final-file-1 plus absence despite five successful SETs. The analyzer required two selected states. The repaired generation rendezvous required each reader to validate two targets and absence before the writer advanced; it also distinguished ENOENT from other errors. Raw `results/experiments/namei-ext-target-lifetime-preflight/20260801T071055Z-target-lifetime-preflight08/`. Later normal/KASAN observations are scoped by [preflight10](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-target-lifetime-preflight10-kcsan-negative.md).

## Root cause

The runner and analyzer had different engagement contracts, so sufficient state coverage depended on scheduling.

## Options and trade-offs

Longer stress may increase coverage probabilistically. Explicit rendezvous makes required classes observable at instrumentation and scheduling cost, while separate concurrent stress avoids mistaking coordination for arbitrary overlap. Treating any error as absence changes Linux meaning. Full source behavior, stock safety and performance remain separate questions.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence.

## Notice it early

List required state classes in the workload before running it. Recompute coverage from raw observations, and distinguish intended absence from unrelated failures.
