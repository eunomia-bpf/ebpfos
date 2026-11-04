# A work-item join does not include its descendants

Question: when work created by final file release queues a second item on
another queue, does joining the first item—or flushing its whole queue—also
join the second item?

Setup: a native module and C++ client in four-vCPU KVM. An anonymous file's
release method queues a parent item. That parent sleeps until the client
begins its join, then queues a distinct child item on a separate ordered
queue. The child is held either pending behind a blocker or already sleeping.
The client observes it after joining the parent, then flushes or cancels the
child separately. A 3 or 20 ms timer releases executions that must finish.
Four repeats cover two child states, two parent joins, two child joins and
two holds: 64 cases. Native text and observation storage stay allocated.

Result: all 64 parent joins returned with the child still owning a reference.
Parent item flush took 50.760–246.780 us; parent queue flush took
45.510–285.980 us, including producing the child and fixture coordination.
Child drains with holds took 3.095–3.272 or 20.112–20.405 ms. Pending child
cancellation skipped 16 bodies and took 57.620–183.300 us including blocker
cleanup. Running cancellation waited for 16 bodies and returned false.
The remaining 32 child bodies ran through flush. All 64 objects were freed
on close and the module unloaded successfully.

What it teaches: joining a producer finishes that producer, while work it
created elsewhere remains a separate effect. Even flushing the producer's
whole queue does not include another queue. The runtime's effect ledger must
account for the new registration before treating the version as removable.
Both callback fields still stored native addresses after their joins; this
fixture removes those addresses by freeing their objects.

[Analysis](analysis.md), [65-record CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-release-work-descendant.md).
Raw: `results/px1-release-work-descendant-20261010a/`, retained compressed and
untracked. No whole-image batch was run. Use the existing
`experiments/proto/archive/runtime/rcu-function-switch/run.py --probe` runner to reproduce;
`extract.py --run <raw-path> --out <csv>` extracts the retained run.

Next question: if teardown unregisters a notifier while a notifier callback
is sleeping, does unregister wait for that callback, and what state can the
callback still change before it returns?
