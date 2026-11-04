# What robust notifier rollback actually restores

Question: after a robust notifier call reports failure, does Linux restore
all callback state, including changes made by the failing callback?

Setup: three native callbacks change three separate fields in KVM. Their
priorities impose order 0,1,2 despite registration order 2,0,1. Vary the
forward failure position (0,1,2 or none), whether the failing callback undoes
its own change, and which compensation callback fails before undoing.
Blocking and caller-mutex-protected raw chains supply 64 combinations. Record
every callback's action, before/after field, return, failure snapshots and
final fields. No concurrent producer, sleep, migration or code retirement.

Result: all 64 cases matched the measured protocol. Of 48 deliberately failed
forward calls, 30 retained changes and only 18 restored all fields. Linux did
not compensate the failing callback itself. All 24 cases with local cleanup
removed that callback's own change, but six still retained earlier changes
because compensation failed. Twelve compensation failures returned -EBUSY;
the outer API kept reporting the original -EIO. Four stopped before invoking
a remaining compensator. Compensation visited earlier callbacks in forward
priority order, not reverse order. The 16 success cases kept all three changes.
Native call intervals were 0.220–0.880 us blocking or 0.140–0.340 us raw for
failed calls; these tiny fixture intervals are not product performance claims.

What it teaches: the native robust notifier API supplies a compensation pass,
not an automatic all-or-nothing transaction. A failing callback must handle
its own partial effects, and compensation failure/order need explicit state
reasoning. Compilation must preserve the actual callback protocol and returns.
Stronger switching rollback cannot be inferred from this API alone.

[Analysis](analysis.md), [66-record CSV](measurements.csv), and
[lesson](../../../../../archive/lessons/px1-notifier-robust-rollback.md).
Raw: `results/px1-notifier-robust-rollback-20261010a/`, compressed, retained and
untracked. Build and the first KVM run succeeded. No whole-image batch ran.
Use `experiments/proto/archive/runtime/rcu-function-switch/run.py --probe` for this module and
`extract.py --run <raw-path> --out <csv>` for extraction.

Next question: if two successful notifier callbacks change the same object
in sequence, can forward-order compensation restore that object's original
state, or does their dependency require a different inverse protocol?
