# Restoring a timerfd schedule did not restore its unread count

A timer's interval and next deadline do not describe all outstanding progress. Disarming can destroy unread expiries inside the same retained timer object, so restoring its schedule and checkpoint fields can still lose Linux-visible notifications.

## What happened

On 2026-10-10 [84564c7d](https://github.com/eunomia-bpf/ebpfos/commit/84564c7d), the native KVM [periodic-timer-rollback prototype](../../experiments/proto/archive/runtime/periodic-timer-rollback/README.md)
accumulated three unread expiries, queried the timer's schedule, disarmed it,
and injected failure after one, two or three candidate-field writes. Restoring
the old absolute phase and interval on the same descriptor reported two
expiries against Linux's reference total of five in all 12 negative controls.
The checked old checkpoint fields stayed intact, but pending progress did
not. Evidence: `results/px1-periodic-timer-rollback-20261010a/console.log.gz`.

## Root cause

Linux's `do_timerfd_gettime` can forward the periodic timer and account for
overruns in its internal unread count; the returned schedule does not include
that count. `timerfd_setup`, reached by `timerfd_settime` even for disarm,
clears the count. Saving interval and next deadline therefore omits state
that the disarm destroys. The timer object and its phase can survive while
its accumulated notifications do not.

## Options and trade-offs

Restoring schedule and fields is simple and preserves phase, but loses accumulated Linux progress in this control. Retaining the old registration avoids that loss and preparation syscalls, but requires a publication policy that can leave it active. Explicitly draining and retaining the count costs a read and checkpoint coordination; it preserves progress only if transferred exactly once. This is no general instruction to drain every timer. Neither native policy establishes stock admission or a performance advantage. These alternatives address Design P4/P5 and Safety.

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

## Decision and rule location

[Design Safety](../design.md) owns rollback, abstract-state preservation and
effect rebinding. This adds a concrete timer API trap without adding a product
runtime, verifier change or admission rule. General compiled timer migration and retirement remain open.

## Notice it early

Accumulate unread expiries before preparation, inject failure after each candidate write, and compare resumed totals against an unread reference. Check the checkpoint after any deliberate drain and distinguish preserving a descriptor from preserving its pending state.

## Related lessons

[Pending-work rollback](px1-rollback-pending-work.md), [periodic expiry counts](px1-periodic-expiry-count.md), [overdue notification](px1-overdue-timer-notification.md), [effect retirement](effect-ledger-retirement.md).
