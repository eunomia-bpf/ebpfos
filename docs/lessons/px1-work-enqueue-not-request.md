# A work enqueue result did not account for source requests

The return value of queue_work describes whether an invocation was scheduled, not whether a source request was accepted or how many payloads exist. Treating successful enqueue attempts as the request ledger can lose work during pending or disabled phases.

## What happened

On 2026-10-10 [d8e8334f](https://github.com/eunomia-bpf/ebpfos/commit/d8e8334f) submitted 4,096 distinct native requests while a work item was pending and another 4,096 while disabled. Every enqueue returned false. A policy storing only requests whose enqueue succeeded lost all 8,192; four cases retaining requests in an independent FIFO delivered all 32,768 IDs/payloads exactly once after pending-item cancellation and callback rebinding. See [the report](../../experiments/proto/archive/runtime/work-request-coalescing/README.md) and `results/px1-work-requests-20261010a/console.log.gz`.

All producers joined before reopening; the diagnostic explicitly supplied its request registry and retained both code bodies. Concurrent reopening, overflow/backpressure, layout migration and BPF admission were not tested. Single-run times describe this setup, not ordinary call cost or latency bounds. This lane did not repeat it.

## Root cause

Already-pending and disabled scheduling attempts can both return false. Neither return encodes source request multiplicity or payload retention.

## Options and trade-offs

Keeping only successful enqueues is simple and wrong for the test’s distinct-request semantics. An independent locked FIFO preserves those requests with storage and synchronization costs; canceling an invocation leaves that state intact and one resumption drains it. A source that intends only a coalesced notification has different obligations, so inserting a FIFO everywhere would change semantics. P4/P5 require actual source state/effect analysis and stock-admitted compiled switching, including reopening races; this manual registry does not establish them.

## Decision and rule location

[Design Safety](../design.md) owns abstract-state and effect-ledger preservation; [AGENTS.md](../../AGENTS.md) owns bounded native evidence. The diagnostic adds no product mechanism or blanket request-retention rule.

## Notice it early

Track source requests and payloads independently of scheduling returns; distinguish coalesced notifications from distinct requests and test both pending and disabled arrival phases.

## Related lessons

[px1 rollback pending work](px1-rollback-pending-work.md), [px1 work flush generations](px1-work-flush-generations.md), [effect ledger retirement](effect-ledger-retirement.md).
