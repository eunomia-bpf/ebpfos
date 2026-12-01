# Rollback preserved state but lost a suppressed work invocation

Rollback can keep the old code and every post-drain state byte yet still lose source progress if quiescence suppressed a pending invocation. Re-enabling a work item permits future enqueue operations; it does not reconstruct an enqueue that was rejected during drain.

## What happened

On 2026-10-10 [a0c636c5](https://github.com/eunomia-bpf/ebpfos/commit/a0c636c5) disabled a self-rearming native work item in KVM, allowed one logical step to finish, and injected failure in unpublished migration storage. Preserving old bytes/binding and merely enabling left 63 steps unfinished. Nine aborts that also queued one resumption completed all 64 steps exactly once across three field-write failure positions. See [the report](../../experiments/proto/archive/runtime/rearming-work-rollback/analysis.md) and `results/px1-rearming-rollback-20261010a/console.log.gz`.

A stale-snapshot negative control duplicated one effect despite ending at count 64; that recurrence of the existing snapshot trap is recorded in [its lesson](switching-rollback-state.md). The test knew one successor was suppressed and had no other producer. This workstream reran none of the native cases.

## Root cause

Draining disabled the work item and rejected the active callback’s tail enqueue. The preserved next-step state had no queued invocation to advance it.

## Options and trade-offs

Merely re-enabling is inexpensive but loses the tested pending progress. Explicit resumption preserves this single-successor source protocol but requires accurate accounting of suppressed work. Multiple producers, coalescing or I/O need their own source semantics, not an unconditional requeue rule. Unpublished candidate storage avoids partial migration changes but does not by itself restore liveness. P5 requires a stock-admitted compiled runtime with effect accounting; these native bounds establish neither a general rollback proof nor cancellation latency.

## Decision and rule location

[Design Safety](../../docs/design.md) owns rollback and effect-ledger reversal; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded evidence. The native diagnostic adds the pending-progress obligation without a new product mechanism.

## Notice it early

After injected abort, check queued progress as well as old bytes and entry binding. Track effects separately from the final counter and resume only work known to have been suppressed.

## Related lessons

[px1 work flush generations](px1-work-flush-generations.md), [switching rollback state](switching-rollback-state.md), [effect ledger retirement](effect-ledger-retirement.md).
