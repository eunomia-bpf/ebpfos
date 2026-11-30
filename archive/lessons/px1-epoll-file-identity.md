# Reusing a descriptor number did not preserve its epoll watch

A descriptor number and event cookie do not preserve a watch when the underlying Linux file object is replaced. Pending readiness can survive in the replacement source while a sleeping consumer's registration is absent.

## What happened

On 2026-10-10 [e9bd3a3d](https://github.com/eunomia-bpf/ebpfos/commit/e9bd3a3d), the native KVM [epoll-timer-replacement prototype](../../experiments/proto/archive/process-versions/epoll-timer-replacement/analysis.md)
observed a task asleep in `epoll_wait`, closed the last reference to its watched
timerfd, and created a new timerfd at the same descriptor number. All 24
replacement cases returned `ENOENT` when attempting `EPOLL_CTL_MOD` on the new
timer. In eight controls without ADD, the timer expired after 50 ms but the
waiter timed out at 300 ms. The replacement retained one unread expiry.
Evidence: `results/px1-epoll-timer-replacement-20261010a/console.log.gz`.

## Root cause

Linux's `ep_find` in [fs/eventpoll.c](../../kernel/fs/eventpoll.c) looks up the
pair of file object and descriptor number. `eventpoll_release_file` removes
watches when the old file is released. The same integer names a different file
after replacement, so copying that integer and event cookie does not recreate
the registration. The cookie identifies an event to the consumer; it does not
establish a watch on the replacement object.

## Options and trade-offs

Retaining the original file and watch avoids reconstruction but constrains object replacement and retirement. Reusing the descriptor and issuing MOD is cheap, yet fails for the new file in this control. Explicit ADD rebuilds the dependent registration and preserves this level-triggered source's retained event; it costs registration work and needs source-specific progress and lifetime reasoning. No performance difference was isolated. An edge-triggered or one-shot source, aliases or concurrent readers require separate analysis. These are native API policies, not stock admission of switching code, and fit [Design P4/P5](../../docs/design.md).

Adding the watch before expiry woke the original waiter in all eight cases.
Adding it after independently confirming the new timer was already readable
also woke that waiter in all eight cases. The waiter had not returned before
ADD. Explicit ADD after the negative control's timeout recovered an event in
all eight cases. Each event retained the logical cookie; reading the one expiry
cleared readiness, then watch removal and descriptor cleanup succeeded.

This timer's level-triggered readiness retained progress during the unwatched
interval. It supplies a concrete source-specific recovery mechanism alongside
the [timer unread-count finding](timer-lifetime-and-deadlines.md#px1-timer-disarm-unread-count), not a general
guarantee for callbacks or other notifications. An effect ledger must account
for the source object and dependent registration, not just copied descriptor
fields. Preserving data and progress alone cannot wake a sleeping consumer
whose watch still refers to an old object or was removed with it.

The test uses one waiter, no descriptor aliases and no concurrent reader. It
does not replace code, inspect every retired-code pointer, test edge-triggered
or one-shot watches, or admit eBPF. Duplicated file references are the next
unanswered lifetime question.

## Decision and rule location

[Design Safety](../../docs/design.md) owns abstract-state preservation and effect
rebinding. This records a Linux registration trap without adding a product
runtime or admission rule. General compiled replacement remains open.

## Notice it early

Replace the watched object at the same descriptor number with a waiter already asleep. Test registration before and after readiness, observe MOD/ADD errors, and distinguish an unread source event from successful notification to its consumer.

## Related lessons

[Unread timer count](timer-lifetime-and-deadlines.md#px1-timer-disarm-unread-count), [wait rebinding gap](px1-wait-rebind-wakeup-gap.md), [effect retirement](effect-ledger-retirement.md), [rollback pending work](px1-rollback-pending-work.md).
