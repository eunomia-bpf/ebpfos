# Reader failure after writer commit could invite a duplicate append

When one provider has committed an append, returning an ordinary retryable failure or replaying that writer can duplicate completed work. A lagging reader must not serve stale data.

## What happened

The 2026-08-18 [historical plan-review](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/plan-review.md) rejected reader-first mutation and undefined writer-ahead failure handling. [historical independent-dispatch-plan](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-plan.md) places linearization at writer commit and closes reads while replay lags. [historical split-reader-repair-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) at `36ce510c` records an injected post-commit reader fault, exactly-once append, EREMOTEIO on a corrupt repair and successful later repair from writer state. Raw `/home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a`. It explicitly excludes reboot recovery, multi-route repair and lineage retirement.

## Root cause

A coupled operation has an irreversible visible commit before all replicas have caught up. Repeating the whole operation treats that partial completion as if nothing happened.

## Options and trade-offs

Reader-first execution risks exposing uncommitted bytes. Best-effort asynchronous replication risks stale Linux reads. Writer-first exact recovery preserves the committed operation but requires fencing, retained deltas and validation, increasing latency and effort. These source/state obligations must be implemented by compiled components; stock admission alone says nothing about replica coherence or speed.

## Decision and rule location

[Design P4/P5 and replacement](../design.md) owns Linux state, typed exports and atomic replacement; [AGENTS.md](../../AGENTS.md) keeps runtime policy in compiled components and stock verification unchanged. These hand-written native/BPF experiments are retired; their bounded results are not a compiled switching proof.

## Notice it early

Inject failure immediately after the real writer commit. Compare append counts, every returned prefix, writer state and a failed repair before reopening reads.
