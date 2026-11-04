# A successful ring resize can resume an entered sleeping write

A suspended Linux call can retain completed work while rereading an object whose child storage has changed. Freezing that storage at entry or restarting the call can change its behavior. The [native analysis](../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/analysis.md) distinguishes this data-lifetime boundary from code replacement.

## What happened

On 2026-10-10, the corrected guest used native Linux 7.1.8-b809cfaaf37b-dirty #63, GCC/G++ 13.3 and four-vCPU QEMU 8.2.2 KVM. The [analysis and CSV](../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/analysis.md) retain both the initial private-completion failure and the corrected run; the first failure has no measured case rows.

The [48-case native KVM prototype](../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/README.md)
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

## Root cause

The native write retains its iterator/progress and rechecks live pipe state
after waking. Resizing a child array does not require restarting that call
or freezing its capacity at entry. For compiled waits, preserve those source
loads, data lifetimes and wake/recheck ordering. Keeping an obsolete array
pointer across the wait would ignore the source's replacement boundary.

## Options and trade-offs

Deferring every resize until the write exits would avoid that boundary but
would also prevent the growth that released this blocked call. These are
requirements under [design P4/P5](../../docs/design.md#safety), not a new product route.

Restarting from entry would duplicate the completed prefix. Retaining the source continuation and rereading child storage preserves the observed Linux behavior, but a compiled runtime must establish object lifetime and wake ordering across that wait. Stock admission, implementation effort and compiled-call costs remain unmeasured by this native fixture. These are design implications, not a tested replacement protocol. [Producer limits](../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/analysis.md#what-it-teaches-and-limits).

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/analysis.md)
cover both raw directories, including the first failed private-completion
observation and corrected run. The observer changes no pipe or wait metadata,
pins no pages and compares saved addresses only while their owners remain
live. This is one writer with resident native code, not parent-type BTF
migration, wait restart reconstruction, competing-writer arbitration, RCU
quiescence, eBPF switching or code retirement.

## Decision and rule location

The fixture selects no compiler rule. [Design Safety](../../docs/design.md#safety) owns faithful waits and switching; preserve the live reads and completed prefix when implementing them. The [completion-token lesson](px1-completion-token-second-wait.md) owns the observer repair separately.

## Notice it early

Inspect source loads on both sides of a wait. Observe one entry/return, its completed prefix, live wait entry and full byte history; capacity and final byte count alone miss a restart. The [48-case CSV](../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/measurements.csv) retains those separate observations.

## Related lessons

[Ring and cached-page ownership](px1-pipe-ring-resize-preserves-cache.md), [capacity restoration](px1-pipe-growth-restore.md), [sleeping inherited callers](px1-sleeping-pipe-views.md), [switching proof scope](switching-proof-scope.md).

## Several sleeping writers consume separate added slots

The [24-case writer-chain follow-up](../../experiments/proto/archive/process-versions/pipe-growth-writer-chain/analysis.md)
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

## A fresh call can append ahead of the retained wait

The [fresh-writer control](../../experiments/proto/archive/process-versions/pipe-fresh-writer-merge/analysis.md)
answers that question with two native KVM guests, each passing 24 cases.
After growth released A/B into two added slots, a fresh nonblocking call D
appended to B in all sixteen short-buffer cases while C retained the original
exclusive entry/function, interruptible and off CPU. All eight full-page
controls returned `EAGAIN`. Slot count stayed four. A distinct open file
description shared the same pipe/operations, leaving the older callers'
file blocking. C finished only after the freeing read. Every original call
returned once, and every byte matched D-before-C ordering through EOF.

Per guest, 72 original calls and 24 fresh attempts transferred 295,168 bytes;
successful fresh calls appended 64 bytes. The native merge attempt precedes
the allocation/wait loop, so the new entry reaches a path the retained wait
has already passed. This directly measures the fresh/entered distinction,
not actual replay or compiled replacement. Zero earlier byte effects alone
cannot establish entry-restart equivalence. Preserve program position,
source state rechecks and slot versus append-space accounting.

Raw `results/px1-pipe-fresh-writer-merge-20261010a/` and `...b/`, their
61-record CSV and analysis preserve both guests, watchdogs, serial insertions
and host extraction/documentation/preflight failures. Only the client's request label
changes between guests. Corrected fresh-call samples span 1,790–6,740 ns for
merge and 1,390–5,760 ns for rejection, with no latency bound or universal
fairness claim. Code stays native/resident; this establishes no migration,
quiescence, eBPF switching or retirement result.
