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

## Several sleeping writers consume separate added slots

The [24-case writer-chain follow-up](../../experiments/proto/pipe-growth-writer-chain/analysis.md)
extends this wake/recheck fact to two and three already entered native calls.
Growth from two full slots to four completed two writers without a read in
every case. A third writer retained its original exclusive entry/function,
interruptible and off CPU, through a 3/20 ms hold, until one original page
was read. All 60 calls returned once and all 278,688 bytes matched through
24 EOFs. Raw: `results/px1-pipe-growth-writer-chain-20261010a/`; the adjacent
29-record CSV retains every source observation and two exact serial messages.

Even 1/7-byte entered writes used separate new buffers, filling four slots
with only 8,194/8,206 bytes. Native `anon_pipe_write` attempts a small merge
before its wait loop. After waking, these calls resume that loop and allocate
buffers; they do not retry the earlier merge against the new last page.
The resumed writer's exit permits another writer wake while a slot remains,
and suppresses it once full. This source explanation fits the observations;
the fixture does not count wake callback invocations. Queue order was observed
under controlled starts, with no general fairness claim.

Zero committed bytes before a wait do not by themselves make entry replay
equivalent: a replay could take that earlier merge path against changed
state. Such a replay is not executed here. Preserving the source continuation
retains its program position as well as its data and progress. Growth-to-A/B
return samples span 43,770–275,160 / 71,650–722,860 ns; read-to-C spans
34,640–120,210 ns, with the watchdog notice retained and no latency bound.
Code remains native and resident; these results supply no compiled switch,
BTF migration or retirement proof. A fresh arriving writer while the third
is still waiting is the next concrete test of the earlier merge path.
