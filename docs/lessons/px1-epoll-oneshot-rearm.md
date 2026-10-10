# Rebinding a one-shot watch changed its delivered state

The native KVM [epoll-oneshot-state prototype](../../experiments/proto/epoll-oneshot-state/README.md)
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

Copying the observed mask, which contained only `EPOLLONESHOT`, avoided the
immediate `EPOLLIN` replay. It nevertheless failed to preserve disabled state:
ADD and MOD inserted `EPOLLERR | EPOLLHUP`. All 16 pipe cases using that mask
delivered a hangup after the writer closed while their references stayed quiet.
Timer-only controls would have missed this distinction.

In [Linux fs/eventpoll.c](../../kernel/fs/eventpoll.c), successful one-shot
delivery retains only `EP_PRIVATE_BITS`; `ep_poll_callback` treats absence of
ordinary poll bits as disabled. `do_epoll_ctl` adds error/hangup interest for
both ADD and MOD, so passing the post-delivery mask through either sequence
does not reconstruct that state. The same mask copied through an API need not
have the same meaning as the internal state observed before the call.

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

Effect rebinding must preserve delivery state as well as source progress and
registration identity. [Design Safety](../design.md) owns abstract-state
preservation and effect rebinding; this records a Linux API trap without a
product runtime or admission rule. LS owns the lesson index.
