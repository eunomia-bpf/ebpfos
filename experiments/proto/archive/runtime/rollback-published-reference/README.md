# Rollback after a replacement reference escapes

Question: can restoring an owner's pointer after failed migration leave an
external reader using the abandoned replacement, even after an RCU grace period?

Setup: a native module in KVM copies one retained value into a replacement,
publishes an RCU pointer, injects failure and restores the old pointer. A kernel
thread acquires before publication, during publication or after rollback.
Compare saving an owning reference outside RCU with observing at acquisition
and reloading the owner for the next operation. After `synchronize_rcu`, drop
the replacement's staging reference, let the reader increment its selected
object and sleep for 3 or 20 ms before releasing its reference. Four repeats
give 48 cases. Both objects use the same small native layout; this isolates
publication and lifetime rather than BTF conversion.

Result: all 48 cases matched the recorded reference protocol. Every owner
returned to generation 1 with retained value 100 before the reader's next
operation. In all eight cases that saved generation 2 during publication,
the replacement remained live after the grace period and staging-reference
drop, and the reader changed its value to 101 while the restored object stayed
100. Replacement destruction began another 3.136–3.224 ms or 20.232–20.279 ms
after the staging-reference drop. The other 40 cases freed the replacement
before use and updated generation 1. Both allocations were released in every
case. Grace periods measured 3.412–11.260 ms in this guest.

What it teaches: owner rollback and an RCU grace period do not revoke escaped
owning references or undo the observations made through them. Reference
counting protects lifetime; it does not restore object identity or state.
Reloading selected the restored object here, but changes a saved-reference
operation's behavior and is not a general rollback repair.

[Analysis](analysis.md), [50-record CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-rollback-published-reference.md).
Raw: `results/px1-rollback-published-reference-20261010a/`, compressed,
retained and untracked. The first build and KVM run succeeded. No whole-image
batch ran. Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/rollback-published-reference --out results/<new-run>
python3 experiments/proto/archive/runtime/rollback-published-reference/extract.py --run results/<new-run> --out experiments/proto/archive/runtime/rollback-published-reference/measurements.csv
```

Next question: if a reader writes through an escaped replacement reference
before rollback, can copying the replacement's retained fields back recover
the old object's state without losing a concurrent update to that old object?
