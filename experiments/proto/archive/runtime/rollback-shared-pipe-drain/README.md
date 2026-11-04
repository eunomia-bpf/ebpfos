# A rollback drain consumes another pipe writer's output

**Question.** Can draining unread pipe bytes remove only a failed component's
output when another producer also wrote to that pipe?

**Setup.** A native module writes an uppercase payload and changes four local
request fields. Another process writes a distinct lowercase payload to the
same ordinary Linux pipe, either before or after the module write. Both writes
finish before an injected EIO. Three methods drain everything, drain only the
module's recorded byte count, or fail before its write and drain nothing as a
control. All restore the saved local fields; no retry runs. Three methods ×
two orders × module lengths 1/7 × other lengths 1/5 × two patterns × two
repeats give 96 KVM cases. The client reads the remaining stream through EOF.

**Result.** All 96 cases restored the saved fields. Full drains lost the other
producer's output in all 32 cases. Count-limited drains preserved it in all 16
module-first cases, but all 16 other-first cases returned the correct remaining
length with wrong bytes. Those cases discarded 32 unrelated bytes and exposed
32 module bytes. All 32 pre-write controls preserved the other output. Native
snapshots showed both producers' writes merged into one buffer in all 64
two-write cases. Rollback measured 0.39–2.53 us with a drain; these are fixture
observations, not switching bounds.

**What it teaches.** A write's byte count does not identify its place in a
shared FIFO stream. Removing unread output is not a selective inverse for
one producer. Correct local restoration, successful writes and correct output
length can conceal corruption of another producer's bytes. This is a native
diagnostic, with no actual code replacement, BTF migration or eBPF admission.
See [analysis](analysis.md), [CSV](measurements.csv) and
[lesson](../../../../../archive/lessons/px1-rollback-shared-pipe-drain.md).

**Raw path.** `results/px1-rollback-shared-pipe-drain-20261010a/` retains five
compressed files totaling 22,287 bytes. The first build and KVM run passed.
The adjacent 29,223-byte CSV includes all cases, verdicts, totals and two exact
serial reassemblies; the raw console is unchanged. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/rollback-shared-pipe-drain --out results/px1-rollback-shared-pipe-drain-new
python3 experiments/proto/archive/runtime/rollback-shared-pipe-drain/extract.py --run results/px1-rollback-shared-pipe-drain-new --out /tmp/rollback-shared-pipe-drain.csv
```

Next question: do packet-mode pipe boundaries prevent these rollback losses,
or does a short drain consume an unrelated packet's unread remainder?
