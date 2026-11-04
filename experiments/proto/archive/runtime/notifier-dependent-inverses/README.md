# Undoing dependent notifier changes

Question: when two successful notifier callbacks change the same field,
does native forward-order compensation restore its original value?

Setup: a native module in KVM registers three callbacks. The first adds a
constant; the second either adds another constant or multiplies; the third
vetoes without changing state. Compare Linux robust notifier compensation
with an explicit control that invokes the two successful callbacks' inverses
in reverse order. Blocking and caller-mutex-protected raw chains, two initial
values, two factors and two increments give 64 cases. Values are chosen so
every division is exact, including during native compensation. Record each
callback's before/after value and return. No concurrent observers or producers.

Result: all 64 cases matched their measured protocol. All 16 native
addition-then-multiplication cases retained a residual of 1, 7 or 49, despite
both undo callbacks returning success. All 16 corresponding reverse-order
controls restored the initial value. Both orders restored the 32 cases with
two additions. All 32 divisions had zero remainder; the veto's original -EIO
was preserved in every case. Native instrumented call intervals were
0.340–0.820 us blocking or 0.260–0.380 us raw for dependent changes.

What it teaches: individually valid inverses and successful callback returns
do not establish restoration of dependent changes. Their composition matters.
Compilation must preserve Linux's actual notifier protocol; stronger rollback
for a component needs a separate account of shared-state dependencies.
The direct reverse-order control answers this fixture's question and is not
a general rollback implementation or an API performance baseline.

[Analysis](analysis.md), [66-record CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-notifier-dependent-inverses.md).
Raw: `results/px1-notifier-dependent-inverses-20261010a/`, compressed, retained
and untracked. The first build and KVM run succeeded. No whole-image batch ran.
Reproduce from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --probe experiments/proto/archive/runtime/notifier-dependent-inverses --out results/<new-run>
python3 experiments/proto/archive/runtime/notifier-dependent-inverses/extract.py --run results/<new-run> --out experiments/proto/archive/runtime/notifier-dependent-inverses/measurements.csv
```

Next question: if migration publishes a replacement object before failing,
can restoring the owner's fields leave an external alias pointing at the
abandoned replacement?
