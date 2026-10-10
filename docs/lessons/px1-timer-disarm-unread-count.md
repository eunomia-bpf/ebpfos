# Restoring a timerfd schedule did not restore its unread count

The native KVM [periodic-timer-rollback prototype](../../experiments/proto/periodic-timer-rollback/README.md)
accumulated three unread expiries, queried the timer's schedule, disarmed it,
and injected failure after one, two or three candidate-field writes. Restoring
the old absolute phase and interval on the same descriptor reported two
expiries against Linux's reference total of five in all 12 negative controls.
The checked old checkpoint fields stayed intact, but pending progress did
not. Evidence: `results/px1-periodic-timer-rollback-20261010a/console.log.gz`.

## Cause and trade-off

Linux's `do_timerfd_gettime` can forward the periodic timer and account for
overruns in its internal unread count; the returned schedule does not include
that count. `timerfd_setup`, reached by `timerfd_settime` even for disarm,
clears the count. Saving interval and next deadline therefore omits state
that the disarm destroys. The timer object and its phase can survive while
its accumulated notifications do not.

Retaining the original registration matched the native reference in 12
cases. Reading the unread three into the old retained count before disarm,
then rearming after failure, matched in 12 more. Each positive policy covered
all three failure positions. Reading transfers source progress and changes
the checkpoint: restoring the earlier count would lose it again. This is
timer-specific evidence for the earlier
[pending-work rollback finding](px1-rollback-pending-work.md), alongside the
[periodic expiry-count control](px1-periodic-expiry-count.md).

No candidate code or timer was published; old fields were compared at the
post-preparation checkpoint, not against a stale pre-drain count. Comparisons
used a real reference timerfd and stayed within one original period. Both
descriptors were closed after each case. The controlled 10 ms abort interval
ended before the next deadline, so this does not test expiries arriving while
disarmed, concurrent readers or timer code retirement.

## Existing rule

[Design Safety](../design.md) owns rollback, abstract-state preservation and
effect rebinding. This adds a concrete timer API trap without adding a product
runtime, verifier change or admission rule. LS owns the lesson index.
