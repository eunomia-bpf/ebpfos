# A successful completion wait consumes its token

A completion token records a counted event, not a permanent thread-finished
predicate. Waiting successfully and then waiting again can create a fixture
timeout after the thread has already completed its observed work.
[Failed and corrected runs](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md).

## What happened

On 2026-10-10, [12cf8768](https://github.com/eunomia-bpf/ebpfos/commit/12cf87684d5d2260fa79a1370fa739d12607caa8)
published the partial runs and final correction.

The [sleeping-notifier prototype](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/README.md)
first waited for a second caller to finish while an old callback was held.
For SRCU this wait succeeded without invoking the old callback. Later cleanup
waited for the same caller completion again. A single `complete()` had supplied
one token, so the first successful wait consumed it and the second timed out.
Blocking cases did not expose the bug because their first wait timed out
without consuming a token.

Run `results/px1-notifier-sleeping-unregister-20261010c/` recorded the failure
at `final-joins`: callback entries=completed=1, activity=0, chain empty=1,
and zero completion token counts. Those zero counts were not evidence that
the threads had failed to finish. The preceding run `...20261010b/` has the
same fixture source bug but did not identify the timeout phase. Both failed
runs and their repeated partial initializer sequences remain in the
[analysis](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md) and
[104-record CSV](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/measurements.csv).

## Root cause

`kernel/kernel/sched/completion.c` decrements a non-permanent completion's
count on a successful wait. The fix remembers success and skips that second
wait; it still joins the real thread return with `kthread_stop_put`. Run
`...20261010d/` then passed all 32 notifier cases. Treat ordinary completion
as a counted event, and preserve a consumed observation instead of confusing
an empty token count with unfinished execution. `complete_all` has different
permanent-done semantics; substituting it would change the fixture protocol.

## Options and trade-offs

Waiting again is easy but consumes a nonexistent second event. Remembering
the first success requires one fixture state bit and preserves the counted
protocol, while the real thread join still establishes return. `complete_all`
would change the event to permanent completion; polling activity or an empty
chain would supply weaker evidence. These choices affect the test, with no
product performance or stock-verifier result. Faithful synchronization fits
[Design Compilation/Runtime](../../docs/design.md); the [analysis](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md)
retains both failed initializer sequences rather than inferring native failure.

## Decision and rule location

The [native fixture](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/probe.c)
records early wait success and still calls `kthread_stop_put`. [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns honest reporting of incomplete matrices; no product rule was added.

## Notice it early

Record which wait consumed each event, not just `completion_done` afterward.
Add the timeout phase and compare activity, completed callbacks and actual
thread return. The [CSV](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/measurements.csv)
retains the final-joins diagnostic and the separate passing 32-case matrix.

## Related lessons

[Sleeping unregister](px1-notifier-sleeping-unregister.md),
[helper-name collision](fixture-helper-collided-with-linux-entry.md),
[flush return versus completion](flush-return-versus-work-completion.md).

## A persistent private observation event

The later [sleeping pipe ring-resize prototype](../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/analysis.md)
exposed the same consumption mistake without a second timeout. Its first
guest, `results/px1-sleeping-pipe-ring-resize-20261010a/`, failed the final
`one-native-write` check and exited 1. `JOIN` successfully consumed a private
`complete()` token, then `completion_done()` described that empty token
count as unfinished work. The failure console gives the aggregate client
check, not individual snapshots; this cause is source-derived. The displayed
client errno 16 was left over from the expected pipe-shrink `EBUSY`.

This fixture intends a permanent worker-finished notification, including
repeated observations after an early growth-path wait. Both terminal private
notification sites were changed to `complete_all()`, followed by an actual
`kthread_stop_put` join before initializing the next case. This intentionally
changes the private observer protocol; it does not change native pipe
synchronization. `completion_done` does not count remaining waiters; the
real pipe wait queue is observed separately. The corrected second guest
passes all 48 cases. Original module/client sources, both consoles and the
failure/notice/case data are retained in the adjacent 56-record CSV.

Remembering a consumed success remains appropriate for a counted protocol,
as in the notifier experiment above. A persistent completion is appropriate
for this explicitly permanent private event. Neither repair authorizes
substituting persistent completion for a counted event in compiled Linux.
