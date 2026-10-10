# A work enqueue result did not identify an accepted request

The native KVM [work-request-coalescing prototype](../../experiments/proto/work-request-coalescing/README.md)
submitted 4,096 distinct requests while a work item was pending and another
4,096 while it was disabled. Both phases returned false for every `queue_work`
attempt. A negative policy stored only requests with successful enqueues and
lost all 8,192. Four cases with an independent FIFO preserved all 32,768 IDs
and payloads across pending-invocation cancellation and native callback
rebinding. One new callback drained each case, with no duplicate deliveries.
Evidence: `results/px1-work-requests-20261010a/console.log.gz`.

## Cause and trade-off

Linux's `queue_work_on` returns false when the item is already pending or
when its disable state rejects scheduling. Enqueue success is a fact about
scheduling that work item; it is not a count of source requests. A switching
ledger that treats the return value as request acceptance cannot reconstruct
their multiplicity or payloads. The prototype's FIFO represents those
requests independently, at the cost of storage and a producer/consumer lock.
Canceling a pending invocation leaves that FIFO intact, and an explicit
resumption lets new code process it. This conclusion depends on the test's
request semantics; sources whose work means only a coalesced notification
have different retention requirements.

All producers were joined before reopening. This result does not show that
the FIFO/reopening sequence handles concurrent new arrivals, nor does it
discover source request queues automatically or prove a compiled switch.

## Existing rule

[Design Safety](../design.md) owns effect-ledger accounting and preservation
of abstract state. This extends the [pending-work rollback result](px1-rollback-pending-work.md)
from one known successor to many distinct requests. No product implementation
or admission rule was added.
