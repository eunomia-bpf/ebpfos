# Redirected completion can wake a consumer reading stale result state

Delivering a completion to a replacement request does not redirect result
stores through an admitted producer's saved old pointer. Synchronization and
result ownership are separate parts of that operation's behavior.

## Measured evidence

The [native request prototype](../../experiments/proto/completion-result-owner/README.md)
gates a producer that captured the original request before publication. The
request carries a native completion, result, sequence and status. After copying
semantic state, one method leaves producer stores on the original but reloads
only the signal target. A consumer parks on the selected request and reads its
fields immediately after the actual completion wait returns.

KVM `results/px1-completion-result-owner-20261010a/` delivered all 48 notifications.
All 16 completion-only redirects nonetheless read the initial copied result,
sequence 23 and `-EINPROGRESS` status. The original held the produced result,
sequence 24 and success or `-EIO` status in the same post-wait observation.
All three selected fields were stale in every such case. Unchanged objects
and whole-request reloads returned all 32 expected field sets. Persistent
`complete_all` state and ordinary token consumption behaved correctly in all
cases, including stale-data cases; both queues were empty after every join.
[Analysis and adjacent CSV](../../experiments/proto/completion-result-owner/analysis.md)
retain 50 records, 15,582 bytes. Locked copy/publication measured 80–500 ns;
this is not an ordinary-call benchmark or general switching bound.

## Cause and replacement boundary

The [previous saved-producer lesson](px1-completion-old-producer.md) showed a
notification stranded on the old completion. Redirecting that notification
removes its delivery failure here, but the producer still writes a different
request object from the one the consumer reads. Write completion precedes
signal entry in every recorded case. The consumer observes those produced
values in the original, so this run does not identify insufficient memory
ordering as the cause of stale selected fields.

[Native completion source](../../kernel/kernel/sched/completion.c) operates
on its passed completion, not the surrounding request's result fields.
[Design](../design.md) owns faithful replacement and state migration. The
fixture's whole-request reload chooses one object for stores and signaling
and preserves the tested result. It changes native addressing explicitly;
publication does not automatically rewrite the producer's saved stack pointer.

The requests share one native layout and remain resident. No subsequent
publication intervenes between whole-request selection and signal. Arbitrary
old frames, concurrent switching, payload conversion, externally visible side
effects, consumer retries, rollback, reclamation, BTF migration and compiled
eBPF remain untested. The experiment adds no forwarding or coexistence path
to the product.

## Discriminating control

Check notification delivery and payload values separately. Record which object
receives each store and which queue receives the signal, then read both objects
after the consumer's wait. Include success and error statuses: a completed wait
can still leave the selected request reporting that work is in progress.
