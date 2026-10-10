# A successful ring resize can resume an entered sleeping write

The [48-case native KVM prototype](../../experiments/proto/sleeping-pipe-ring-resize/README.md)
changed a full two-slot pipe while one real `kernel_write` slept. Half the
writes had already produced two full pages; the others had made no progress.
Growth to four slots let all 16 corresponding calls finish without any reader
drain. Rejected one-slot shrink and successful same-size replacement left 32
calls waiting with the same entry/function through 3/20 ms holds, until a
read freed a slot.

Every same-size case recorded one additional voluntary context switch by the
resized snapshot. Native `pipe_resize_ring` wakes writers after every
successful array replacement, even when capacity is unchanged. The measured
switch is consistent with that wake/recheck; it is not a counted callback.
Failed shrink returns before the source wakeup. Its observed voluntary-switch
delta was zero in all 16 cases.

All 48 workers entered and returned from `kernel_write` once, with their full
requested results. All 393,408 read bytes matched through 48 EOFs. In 24
partial-progress cases the earlier two-page prefix appeared exactly once.
Growth-to-original-write return took 19,150–244,570 ns in this guest; clock
instability notices and scheduling preclude a latency bound.

The native write retains its iterator/progress and rechecks live pipe state
after waking. Resizing a child array does not require restarting that call
or freezing its capacity at entry. For compiled waits, preserve those source
loads, data lifetimes and wake/recheck ordering. Keeping an obsolete array
pointer across the wait would ignore the source's replacement boundary.
Deferring every resize until the write exits would avoid that boundary but
would also prevent the growth that released this blocked call. These are
requirements under [design P4/P5](../design.md#safety), not a new product route.

[Analysis and adjacent CSV](../../experiments/proto/sleeping-pipe-ring-resize/analysis.md)
cover both raw directories, including the first failed private-completion
observation and corrected run. The observer changes no pipe or wait metadata,
pins no pages and compares saved addresses only while their owners remain
live. This is one writer with resident native code, not parent-type BTF
migration, wait restart reconstruction, competing-writer arbitration, RCU
quiescence, eBPF switching or code retirement.
