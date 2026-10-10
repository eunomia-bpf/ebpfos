# Successful undo callbacks can leave dependent state altered

The [native KVM prototype](../../experiments/proto/notifier-dependent-inverses/README.md)
puts two successful notifier effects on one word: add `delta`, then multiply
by `factor`. A third callback vetoes without changing state. Linux robust
notifier compensation visits the successful callbacks in forward order,
subtracting `delta` and then dividing. All 16 dependent native cases retained
a residual even though both undo callbacks returned `NOTIFY_OK` and every
division was exact. Directly invoking the same inverses in reverse order
restored all 16 controls. Two-addition controls restored in either order.

For `delta=factor*quotient`, the forward undo sequence leaves
`initial+(factor-1)*quotient`. This is an order dependency, with neither a
failing compensator nor rounding required. Individually valid inverse
operations and successful returns are insufficient to establish restoration
of their composition on shared state.

Compilation must preserve the native notifier protocol. This counterexample
is not a reason to silently reverse Linux notifier traversal. Stronger
component migration or effect rollback needs explicit reasoning about which
effects depend on each other's changes. The two-callback reverse-order
control demonstrates this fixture's arithmetic; it supplies no general
ledger, concurrency protocol or rollback implementation.

[Analysis and raw path](../../experiments/proto/notifier-dependent-inverses/analysis.md)
and [64 cases plus two summary records](../../experiments/proto/notifier-dependent-inverses/measurements.csv)
document the measured transitions and timings. Raw is retained under
`results/px1-notifier-dependent-inverses-20261010a/`. This extends the
[independent-field rollback lesson](px1-notifier-robust-rollback.md).
