# Cancelling pending work does not erase an earlier completed effect

## What happened

The [native prototype](../../experiments/proto/work-cancel-pipe-history/README.md)
ran 128 KVM cases on 2026-10-10. Its
[analysis](../../experiments/proto/work-cancel-pipe-history/analysis.md) and
adjacent [CSV](../../experiments/proto/work-cancel-pipe-history/measurements.csv)
cite retained compressed raw under
`results/px1-work-cancel-pipe-history-20261010a/`.

After a work item had written its full pipe payload and returned, the fixture
queued a retry of that same logical request behind an ordered-queue blocker.
`cancel_work_sync` removed the pending retry and returned true. A controller
that retried on that Boolean wrote the payload again in all 16 such cases.
All final statuses/results were correct, while actual pipe readers received
two copies. A matched retained-result control kept one copy in all 16 cases.
Across all 128 cases the receiver observed 64 duplicate bytes.

## Root cause

The [Linux workqueue implementation](../../kernel/kernel/workqueue.c)
removes pending work and separately joins an entered body. The returned
Boolean describes whether work was pending. It contains no history of
earlier completed invocations and does not undo their pipe output. The same
work object can represent a later retry while the request's original effect
has already completed. Confusing pending-invocation cancellation with
request-level nonexecution causes repeated externally visible output.

## Options and trade-offs

The cancellation Boolean is enough to decide whether the pending invocation
was removed; treating it as permission to replay a whole request is cheaper
but loses completed history. Retaining the known write result prevents the
measured repeat and requires request progress to survive requeue or migration.
This fixture had full writes, one request and no racing enqueue. It supplies
no general deduplication or rollback method for partial I/O, concurrent
callers or unrecorded effects.

## Decision and rule location

Under [design P4/P5/P6](../design.md), joining old callbacks and preserving
request progress are separate runtime obligations. A successful pending-work
cancellation cannot establish that the logical request has produced no
output. This experiment adds no product rule implementation or verifier change.

All 64 running cancellations returned false and stayed blocked until the
held body finished, including the 32 cases where the pipe write was already
complete but the result had not been reported. Observed native calls took
3.27108–3.58601 ms or 20.38816–20.74891 ms through configured 3/20 ms holds;
pending cancellation took 0.52–3.62 us. Clocks, handoffs and scheduling are
included. The guest logged a watchdog read timeout, retained in raw and the
CSV reassembly record. These timings establish no general switching bound.
Callbacks and storage remained resident; no actual component replacement,
unmapping, BTF migration or compiled eBPF was tested.

## Notice it early

Test cancellation before entry, before the effect, after the effect but
before reporting, and after a completed invocation has been requeued as a
retry. Inspect the complete actual pipe stream through EOF alongside pending
state, entered bodies and retained progress. Join real callback returns;
an instrumented finished counter alone does not retire the frame. A correct
final result does not establish that the request executed only once.

## Related lessons

[Pending versus running cancellation](px1-mapping-running-work.md),
[a completion retry repeats completed output](px1-completion-retry-pipe-effect.md),
[work enqueue is not a logical request count](px1-work-enqueue-not-request.md),
[partial-effect entry replay](px1-entry-restart-partial-effects.md),
[running body and pending successor](px1-running-work-pending-successor.md),
[serial row interleaving](interleaved-serial-records.md).
