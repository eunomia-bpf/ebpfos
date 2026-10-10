# Default wait-entry flags changed how many tasks a wake released

The native KVM [exclusive-wait-flags prototype](../../experiments/proto/exclusive-wait-flags/README.md)
replaced the first of three already sleeping tasks' registrations with a
new entry at exactly the same queue position. Default flags made the first
entry non-exclusive. A wake limited to one exclusive waiter then successfully
woke tasks 0 and 1 in all eight cases, although its return value was 1.
Unchanged entries and flags-preserving replacement woke only task 0 in all
eight cases each. All 72 tasks eventually resumed once and emptied the queue.
Evidence: `results/px1-exclusive-wait-flags-20261010a/console.log.gz`.

## Cause and trade-off

`init_waitqueue_func_entry` clears flags. Linux's wake traversal charges its
exclusive budget only for a successful callback on an entry carrying
`WQ_FLAG_EXCLUSIVE`. With the rebuilt entry's default flags, task 0's wake
did not spend that budget; task 1's did. The returned count described
exclusive wakes, while the independently counted successful callback returns
and task completions exposed two tasks released.

Holding the queue lock and preserving position avoided the earlier
[notification gap](px1-wait-rebind-wakeup-gap.md) and
[order change](px1-exclusive-wait-order.md), but did not retain the complete
registration semantics. Retaining the exclusive flag preserved selection
here. This is not a rule to copy arbitrary transient wait flags without
understanding their lifecycle: this setup used only default wake callbacks
and one exclusive flag on descheduled tasks.

Readiness remained true and either awakened task could finish. The extra
wake is an observed scheduling change, not evidence of resource corruption
or a general Linux promise that a wake releases at most one task. Both code
bodies remained mapped; no executing callback or sleeping frame was moved.

## Existing rule

[Design Safety](../design.md) owns faithful waiting behavior and effect
rebinding. This supplies a native control for retaining registration state;
it adds no product runtime or admission rule. LS owns the lesson index.
