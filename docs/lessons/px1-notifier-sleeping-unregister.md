# Removing a notifier link is not callback quiescence

The [native KVM prototype](../../experiments/proto/notifier-sleeping-unregister/README.md)
held one callback asleep while unregistering it from blocking and SRCU
notifier chains. All 32 final cases waited for that callback to finish.
SRCU first removed the entry: a second notification returned without a
callback while the old callback remained active. Blocking kept the entry
linked until its reader finished and made the second notification wait.

In all cases the old callback changed staged atomic state from 100 to 101
before unregister returned. An empty SRCU head therefore did not establish
that old code had stopped or lost authority to modify state. The component
runtime's effect ledger must preserve this unregister join before retiring
code or changing state that the old callback may still use. A surviving
notifier block also retained its callback address after unregister.

See [analysis](../../experiments/proto/notifier-sleeping-unregister/analysis.md)
and [CSV](../../experiments/proto/notifier-sleeping-unregister/measurements.csv).
Raw `results/px1-notifier-sleeping-unregister-20261010d/` is the complete matrix;
`...20261010a/`, `...b/`, and `...c/` retain a build collision and two incomplete
fixture runs. Unregister latencies include observation, deliberate holds and
scheduling: 8.755–27.176 ms blocking, 3.396–28.329 ms SRCU. These are bounded
native measurements with code/storage kept resident, not generic performance
costs, eBPF admission or actual code retirement.

The initial helper name `start_thread` also collided with Linux's x86
process-entry declaration. Rename private fixture helpers rather than
changing native interfaces. The [completion lesson](px1-completion-token-second-wait.md)
explains the separate timeout observed and corrected before the final run.
