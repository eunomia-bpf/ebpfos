# A recreated timer timeout did not retain its original expiry

The native KVM [timer-deadline-migration prototype](../../experiments/proto/timer-deadline-migration/README.md)
canceled a pending one-shot timer, transferred its payload into a new layout,
and rearmed a new callback. Restarting the original 200 ms timeout moved
the deadline 51.21–52.17 ms in eight cases. Keeping the original absolute
expiry retained it in eight future-deadline cases. In eight cases whose
forced migration pause crossed the deadline, rearming the past expiry
delivered exactly one callback 24.75–48.68 microseconds later, necessarily
late relative to the original deadline. Evidence:
`results/px1-timer-deadline-20261010a/console.log.gz`.

## Cause and trade-off

A relative timeout recreates duration from the new arm time, not the original
expiry. The absolute expiry describes the outstanding event more accurately
for this one-shot source behavior. Passing that expiry during replacement
does not erase the event: eight deliberate skip controls left no new timer
active and produced no callback during 20.85–21.02 ms observation windows.
An explicit repair arm at the saved expiry delivered each event once.

Retaining fields and the callback's type therefore did not by itself retain
the registration's timing state. Canceling prevented an old callback from
running during this manual field transfer; cancellation through rearm
included a forced 20 or 200 ms pause. No protocol can deliver on the original
deadline while this setup has deliberately removed its only timer. Retaining
an overdue notification restores delivery here, not timely delivery or a
general liveness bound.

This control uses native high-resolution monotonic one-shot timers, no
concurrent producers, no active old callback, and both code bodies remain
mapped. It does not establish periodic missed-expiry handling, wall-clock
changes, automatic BTF migration, rollback or individual code unloading.

## Existing rule

[Design Safety](../design.md) owns abstract-state preservation and effect
rebinding. This adds timer timing evidence alongside the earlier
[in-flight callback version control](px1-callback-entry-snapshot.md);
it adds no product runtime or admission rule. LS owns the lesson index.
