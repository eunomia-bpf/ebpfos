# A successful completion wait consumes its token

The [sleeping-notifier prototype](../../experiments/proto/notifier-sleeping-unregister/README.md)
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
[analysis](../../experiments/proto/notifier-sleeping-unregister/analysis.md) and
[104-record CSV](../../experiments/proto/notifier-sleeping-unregister/measurements.csv).

`kernel/kernel/sched/completion.c` decrements a non-permanent completion's
count on a successful wait. The fix remembers success and skips that second
wait; it still joins the real thread return with `kthread_stop_put`. Run
`...20261010d/` then passed all 32 notifier cases. Treat ordinary completion
as a counted event, and preserve a consumed observation instead of confusing
an empty token count with unfinished execution. `complete_all` has different
permanent-done semantics; substituting it would change the fixture protocol.
