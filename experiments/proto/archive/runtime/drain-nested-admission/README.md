# Closing admission while old calls need descendants

Question: can closing a component's entries to drain old calls block a
nested call that an already admitted parent needs before it can return?

Setup: a native module in KVM admits a parent with generation tag 1, then a
manager closes a Linux wait-queue gate and waits for the active count to reach
zero. The parent needs either a direct nested call or a child on another kernel
thread. Compare closing every entry, allowing descendants on the parent's
task, and passing an explicit old-generation permission to the descendant.
An unrelated late caller waits at the same closed gate. Observe for 3 or 20 ms,
then release any blocked descendant with a diagnostic override. Four repeats
give 48 cases. The override keeps the unrelated caller closed.

Result: all 48 cases matched their recorded policies. Closing every entry
stalled all 16 cases; same-task permission cleared eight direct cases but
stalled eight delegated cases. Explicit descendant permission cleared both
paths (16 cases). All 24 stalls had active count 1, a nested entry waiting,
an unfinished parent and no publication throughout the bounded observation.
They completed after the override. The other 24 published before observation.
Every parent and descendant used tag 1; all 48 late calls used tag 2 after
publication. Final active counts were zero and entry queues were empty.

What it teaches: excluding fresh callers is different from excluding work
needed by existing callers. A drain must account for dependencies of admitted
calls, including work on other tasks. Same-task nesting alone did not cover
delegation. This fixture's explicit permission is a control, not a general
runtime protocol or a proof that arbitrary old work can keep entering safely.
The measured stalls are bounded observations; the unchanged gate's circular
dependency follows from its code, not an indefinitely hung test.

[Analysis](analysis.md), [50-record CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-drain-nested-admission.md).
Raw: `results/px1-drain-nested-admission-20261010a/`, compressed, retained and
untracked. The first build and KVM run succeeded. No whole-image batch ran.
Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/drain-nested-admission --out results/<new-run>
python3 experiments/proto/archive/runtime/drain-nested-admission/extract.py --run results/<new-run> --out experiments/proto/archive/runtime/drain-nested-admission/measurements.csv
```

Next question: if two components close their gates independently while old
calls cross-call each other, can either drain when permissions cover only
same-component descendants?
