# Callback removal follows producers, and detached containers retain addresses

Cancelling a work item did not prevent its timer from queuing it afterwards
(one deterministic callback). Timer shutdown, work cancellation, wait
removal and callback-address release left zero late calls/registrations and
allowed native module unloading. Removal took 10.13 ms.
Evidence: `results/px1-ledger-20261010c/console.log.gz`.

`timer_shutdown_sync` clears the timer function on this kernel; work and wait
containers kept two raw addresses. A detached wait entry uses poisoned
`list_del` links, so `list_empty(entry)` was an invalid membership check
(`results/px1-ledger-20261010a/`); inspect the queue. `docs/design.md` Safety
owns the effect-ledger requirement. This tests three declared effects only.
