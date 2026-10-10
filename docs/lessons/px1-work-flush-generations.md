# A workqueue flush did not finish the self-rearming chain

The native KVM [rearming-work-migration prototype](../../experiments/proto/rearming-work-migration/README.md)
held an old callback before its tail enqueue. A queue flush completed while
its next invocation was still running. In eight other cases,
`disable_work_sync` rejected the active callback's tail enqueue, waited for
its body, and kept rejecting an external enqueue. Migrating the completed
state and explicitly resuming under new code preserved id, flags and count
through 64 new invocations per case. Raw evidence:
`results/px1-rearming-work-20261010a/console.log.gz`.

## Cause and trade-off

The implementation of `__flush_workqueue` advances the queue's work color
before waiting for the preceding generation. A callback requeued after that
point belongs to a later generation. Thus successful flush completion does
not establish that a self-rearming registration has no future code calls.
`disable_work_sync` leaves the work item's disable count raised and drains
the executing invocation, which allows stable state migration in this small
setup. Explicitly enabling and queueing it restores the pending progress.
The measured 11–24 ms drain includes a deliberate 10 ms hold; it is not a
bound on Linux cancellation latency.

This result distinguishes queue flushing from cancellation and disabling;
it does not show `cancel_work_sync` failing to stop self-requeue. Linux's
cancel operation itself temporarily disables the item while draining, but
permits enqueues again on return. Nor does a work-item disable automatically
close other component entry paths or provide an object registry.

## Existing rule

[Design Safety](../design.md) owns effect-ledger retirement, whole-call
epochs and coordinated migration. This extends the
[producer-before-consumer removal](px1-effect-removal-order.md) and
[queued callback state](px1-queued-callback-state.md) evidence to a callback
that is its own producer. No compiler rule or native product runtime was
added; both versions remained mapped during the experiment.
