# Timer, work and wait registrations removed together

**Question.** Which inverse operations and ordering remove a compiled
component's registrations without leaving callback paths into retired code?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0. A timer queues a sleeping work
item and rearms itself. A kernel thread wakes a queue holding a custom wait
callback. A three-entry ledger owns their inverse operations. A deterministic
control cancels the work first and then fires its timer. Correct removal
closes rearming, calls `timer_shutdown_sync`, `cancel_work_sync`, then
`remove_wait_queue`. Keep containers allocated to inspect remaining code
addresses, clear them after synchronization, observe for 30 ms, stop the
external waker, and unload the module.

**Result.** The control executed one work callback after cancellation.
Normal run executed 25 timers, six work callbacks and 27 wait callbacks.
Removal took 10.13 ms (work sleeps for 10 ms). No callbacks occurred during
the post-removal window; no pending timer, busy work, queue membership or
live ledger entry remained. Shutdown cleared the timer function itself;
work and wait containers retained two raw callback pointers until explicitly
cleared. The corrected run unloaded the module successfully.

**What it teaches.** Removal order follows producer dependencies; merely
reversing registrations or cancelling consumers does not suffice. Detached
containers can retain code addresses even after callbacks become unreachable.
This checks three known registrations, not every kernel reference or an
automatically compiled ledger. No eBPF claim.

**Raw.** `results/px1-ledger-20261010c/` (compressed console/build logs,
commands and summary). `20261010a` retained a failed queue-membership check:
Linux `list_del` poisons links, rather than making the removed entry an empty
list; corrected check uses the queue. `20261010b` passed before the runner
added module unloading.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/runtime/effect-ledger --out results/px1-ledger-new
```
