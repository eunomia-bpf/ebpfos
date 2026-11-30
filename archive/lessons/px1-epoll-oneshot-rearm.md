# Rebinding a one-shot watch changed its delivered state

A one-shot registration's current delivered state is part of the effect being replaced. Reusing its original registration arguments rearms already delivered, unread progress even when the underlying source object stays unchanged.

## What happened

On 2026-10-10 [653d73b8](https://github.com/eunomia-bpf/ebpfos/commit/653d73b8), the native KVM [epoll-oneshot-state prototype](../../experiments/proto/archive/process-versions/epoll-oneshot-state/analysis.md)
delivered one `EPOLLIN | EPOLLONESHOT` event while leaving its source unread.
Both a timerfd and a pipe remained readable, but their untouched native
reference watches stayed disabled. The 80 cases compared retention, DEL/ADD
and MOD with original or observed masks. Evidence:
`results/px1-epoll-oneshot-state-20261010a/console.log.gz`.

Recreating or modifying with the original mask delivered that same unread
progress again in all 32 relevant cases. No additional byte or timer expiry
had been produced. The repeated notification followed an unintended rearm,
not progress duplication inside the source. Explicit application rearm later
reported that retained progress correctly in every reference/candidate pair.

The observed-mask variant exposed a separate [implicit error/hangup interest](epoll-implicit-error-interest.md) trap; avoiding immediate readable-event replay still did not reconstruct a truly disabled watch.

## Root cause

In [Linux fs/eventpoll.c](../../kernel/fs/eventpoll.c), successful one-shot
delivery retains only `EP_PRIVATE_BITS`; `ep_poll_callback` treats absence of
ordinary poll bits as disabled. `do_epoll_ctl` adds error/hangup interest for
both ADD and MOD. The registration API therefore interprets the original full mask as a new armed interest, rather than preserving the prior delivery checkpoint.

## Options and trade-offs

Retaining the disabled registration preserves the tested delivery state and avoids mutation work, but keeps its old cookie until explicit rearm. DEL/ADD or MOD with original arguments is straightforward and changes source-visible event delivery by replaying unread progress. Reconstructing internal disabled state while changing an effect needs more source-specific runtime analysis; merely copying the observed mask has the separate API defect linked above. None of the tested native policies replaces code or establishes stock admission. Reported mutation times include syscall/scheduling cost and establish no latency bound. These choices fit [Design P4/P5 and Safety](../../docs/design.md).

Retaining the actual disabled registration matched both references in 16
cases. That policy retains its old cookie until explicit rearm; it does not
demonstrate how to change a callback or cookie without altering delivery state.
The tests keep file identity fixed, distinguishing this trap from
[replacement file identity](px1-epoll-file-identity.md) and
[aliases retaining old registrations](px1-epoll-alias-watch-lifetime.md).

All pairs retain exactly one unread expiry or byte, consume it once after
explicit rearm, and close their descriptors. There is no concurrent reader,
sleeping consumer, code replacement or retired-code pointer audit. These
observations concern the tested registration sequences, not every possible
migration strategy.

## Decision and rule location

Effect rebinding must preserve delivery state as well as source progress and
registration identity. [Design Safety](../../docs/design.md) owns abstract-state
preservation and effect rebinding; this records a Linux API trap without a
product runtime or admission rule. General disabled-watch migration remains open.

## Notice it early

Deliver an event, leave the source unread, then replace its registration. Compare with an untouched reference before any explicit rearm, and distinguish duplicate notification from duplicate source progress.

## Related lessons

[Implicit error interest](epoll-implicit-error-interest.md), [epoll file identity](px1-epoll-file-identity.md), [alias watch lifetime](px1-epoll-alias-watch-lifetime.md), [unread timer state](timer-lifetime-and-deadlines.md#px1-timer-disarm-unread-count).
