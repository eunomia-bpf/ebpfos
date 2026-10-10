# Re-adding a wake entry did not wake its already sleeping task

The native KVM [wait-entry-rebind prototype](../../experiments/proto/wait-entry-rebind/README.md)
confirmed a kernel task was asleep, detached its wait entry, published a
retained readiness condition and woke the now-empty queue. Re-adding the
entry with a new callback left that task asleep during a 20.23 ms observation
window despite readiness remaining true. An explicit repair wake released it.
Eight recheck cases and eight linked-entry rebindings woke normally, using
only the new callback. Evidence:
`results/px1-wait-rebind-20261010b/console.log.gz`.

## Cause and trade-off

The wake traversal had no entry to visit in the replacement gap. A task
already in `schedule` does not reevaluate its condition merely because the
entry is linked again. Rechecking readiness after re-addition restores a
notification for this retained condition; it does not recover a transient
event that has already vanished. Updating the callback while retaining
membership avoids the gap and shares the lock used by wake traversal.

Both sequences preserve the sleeping task itself in this diagnostic; neither
restarts its function. Wake callbacks were not already executing when changed,
and both native bodies stayed mapped. The measured positive latencies of
28–75 microseconds include scheduling and establish no liveness bound.

## Existing rule

[Design Safety](../design.md) owns effect rebinding and faithful waiting
behavior. This adds wait-queue evidence to the
[work reopening gap](px1-work-reopen-empty-check.md); it introduces no product
runtime or admission rule.
