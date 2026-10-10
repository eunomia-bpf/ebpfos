# Re-adding an exclusive wait entry changed the next resource recipient

The native KVM [exclusive-wait-order prototype](../../experiments/proto/exclusive-wait-order/README.md)
enrolled three actually descheduled kernel tasks in order 0,1,2. Rebinding
task 0's callback while removing and appending its exclusive entry changed
the queue to 1,2,0. Task 1 received the single available resource in all eight
cases. Unchanged entries and linked callback replacement selected task 0 in
all eight cases each. Exactly one callback ran for the first wake, and all
72 tasks eventually consumed one resource each with no queue entries left.
Evidence: `results/px1-exclusive-wait-order-20261010a/console.log.gz`.

## Cause and trade-off

`add_wait_queue_exclusive` appends at the tail. Linux's wake traversal visits
entries in list order and spends its exclusive budget only when a callback
successfully wakes an exclusive task. Moving the first entry to the tail
therefore changes the recipient under these controlled sleeping conditions.
This held even with removal and insertion inside one queue-lock critical
section, so avoiding the earlier [notification gap](px1-wait-rebind-wakeup-gap.md)
did not avoid this separate ordering change.

Replacing the callback in place preserved queue position. Retaining just
the number of registrations, their exclusive flags and their lock protection
was insufficient to reproduce the old queue selection in this diagnostic.
This does not establish global FIFO behavior, starvation, latency bounds,
or a guarantee about arbitrary Linux wait queues. Both code bodies remained
mapped; no in-flight callback or sleeping frame was migrated.

## Existing rule

[Design Safety](../design.md) owns faithful waiting behavior and effect
rebinding. This supplies another native measurement for that requirement;
it adds no product runtime, verifier change or admission rule. LS owns the
lesson index.
