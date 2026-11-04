# Work created by final file release

Question: after a final file drop has returned to user space and its deferred
release method has completed, can work created by that method still retain
the component? What do flushing and cancellation actually remove?

Setup: a small native module and C++ client run in KVM. Each of 64 cases
creates one anonymous file with a release method that queues one work item
and gives it a real object reference. In half the cases an ordered queue's
blocked first item keeps the new work pending; in half the new work is already
sleeping. The client drops the last file reference with ordinary `fput`,
returns to user, observes the resulting work, then flushes or cancels it.
A hard timer supplies a deliberate 3 or 20 ms hold for executions that must
finish. Eight repeats cover each state/API/hold combination. All native code
and observation storage remain resident.

Result: final release completed in all 64 cases while the resulting work
still owned a reference. Pending cancellation skipped 16 bodies and returned
true. Running cancellation waited for 16 bodies and returned false. Both
flush cases ran their 32 bodies. Total drains with holds took 3.096–3.176 ms
or 20.105–20.208 ms. Pending cancellation's complete fixture drain took
33.12–3,669.42 us, including joining the ordered queue's blocker. After draining,
only the control reference remained, but every work item still stored its
callback address. All 64 objects were freed on close; module removal succeeded.

What it teaches: final release can create another asynchronous effect.
Completing that release does not drain the work it creates. Cancellation's
Boolean distinguishes a cancelled pending instance from a running instance
that was joined. A join establishes inactivity; freeing or rebinding a
surviving callback field is a separate storage obligation.

The first build failed before KVM on the removed `no_llseek` symbol. Its raw
build log and diagnostic CSV record are retained alongside the successful
run. See [analysis](analysis.md), [key data](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-deferred-release-work.md).

Raw paths: `results/px1-deferred-release-work-20261010a/` (build failure) and
`results/px1-deferred-release-work-20261010b/` (64-case KVM run), compressed and
retained. No whole-image batch was run. Reproduce with the existing
`experiments/proto/archive/runtime/rcu-function-switch/run.py --probe` runner, then `extract.py
--failed <first-path> --run <successful-path> --out <csv>`.

Next question: if the release-created work queues a second item on another
queue, does joining the first item leave that second callback alive?
