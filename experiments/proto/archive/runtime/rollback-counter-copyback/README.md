# Copying counter state back after failed publication

Question: can copying replacement state back during rollback retain both its
completed increment and an increment through a saved old-object reference?

Setup: a native module in KVM publishes a replacement counter copied from
100. Two kernel threads acquire owning references under RCU, one before
publication and one during it. The replacement thread adds 3 or 11 first;
the old thread adds 7 or 19. Compare discard, overwrite, load/add/store delta
merge and atomic delta merge. Place the old update before the merge snapshot,
between snapshot and store, or after the merge. Two repeats give 96 controlled
interleavings. Restore the owner, wait for RCU, and observe final values,
returned values, references and destruction. A separate native single-counter
replay measures the requested history: replacement increment, then old increment.

Result: all 96 checks matched their recorded protocols. Discard omitted the
replacement increment in all 24 cases. Overwrite lost the old increment in
16/24; load/add/store delta merge lost it in 8/24. Atomic delta merge matched
the replay's final count in 24/24, but its old caller's returned value matched
in only 8/24. Across methods, 24 cases had the correct final count but a
different returned value. Both allocations were released in every case.
Instrumented merge bodies took 30–660 ns; RCU waits took 3.460–14.679 ms.

What it teaches: atomic counter accesses do not make a snapshot and later
store one transaction. An additive merge can preserve this counter's final
total without restoring values already observed by callers. The two native
objects have legitimate separate histories; merging them into one logical
counter is an extra runtime contract. This tests that contract's limits, not
a Linux bug or a general migration repair.

[Analysis](analysis.md), [98-record CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-rollback-counter-copyback.md).
Raw: `results/px1-rollback-counter-copyback-20261010a/`, compressed, retained
and untracked. The first build and KVM run succeeded. No whole-image batch ran.
Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/rollback-counter-copyback --out results/<new-run>
python3 experiments/proto/archive/runtime/rollback-counter-copyback/extract.py --run results/<new-run> --out experiments/proto/archive/runtime/rollback-counter-copyback/measurements.csv
```

Next question: can an admission gate used to drain old calls deadlock when
one admitted call needs a nested component call before it can return?
