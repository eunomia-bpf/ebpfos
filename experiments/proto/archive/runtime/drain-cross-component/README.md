# Cross-component calls during independent drains

Question: can two independently closed components drain old calls that need
each other's entries, with permissions scoped only to the originating component?

Setup: a native module in KVM admits one parent into each of two gates. Each
parent first makes a permitted local call, then needs an entry in the other
component. Two manager threads close the gates. Compare local permissions and
local draining, cross-component permissions and local draining, and
cross-component permissions with a drain of both active counts. Order the
first parent to finish before starting the other under progressing policies,
so any premature publication is observable. Vary close order, call order and
3/20 ms observation duration; two repeats give 48 cases. Unrelated late callers
wait at both gates. Stalls receive a diagnostic group override after observation.

Result: all 48 cases matched their recorded policies. Local permissions stalled
both drains in all 16 cases, despite successful local descent. Cross-component
permissions with local draining progressed, but every case published one
component before an old cross-call subsequently entered it (16 such entries).
The paired drain progressed in all 16 controls with no old entry after
publication. All 96 unrelated callers remained blocked until reopening and
entered with tag 2. All parents, local calls and cross-calls used tag 1;
final active counts were zero and entry queues were empty.

What it teaches: permitting a dependency and choosing the set of calls that
must drain are separate obligations. A component's current active count can
reach zero while an old caller elsewhere can still enter it. The paired
control covers this known two-component dependency; it supplies no general
dependency discovery, migration or code-retirement protocol. Generation tags
stand in for version selection; actual old code stays resident.

[Analysis](analysis.md), [98-record CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-drain-cross-component.md).
Raw: `results/px1-drain-cross-component-20261010a/`, compressed, retained and
untracked. The first build and KVM run succeeded. No whole-image batch ran.
Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/drain-cross-component --out results/<new-run>
python3 experiments/proto/archive/runtime/drain-cross-component/extract.py --run results/<new-run> --out experiments/proto/archive/runtime/drain-cross-component/measurements.csv
```

Next question: when a live wait entry moves to a replacement wait queue,
does preserving its callback and task pointer also preserve exclusive-wake
behavior and the sleeping task's state?
