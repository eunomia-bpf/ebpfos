# Successful undo callbacks can leave dependent state altered

Successful inverses of individual notifier effects need not restore their
composition on a shared field. The measured failure below comes from inverse
order, even when every compensator succeeds and division is exact.

## What happened

On 2026-10-10,
[commit b77cf819](https://github.com/eunomia-bpf/ebpfos/commit/b77cf819736dce9fd9d7dd2c59c4185aeb021506)
published the native counterexample.

The [native KVM prototype](../../experiments/proto/archive/runtime/notifier-dependent-inverses/README.md)
puts two successful notifier effects on one word: add `delta`, then multiply
by `factor`. A third callback vetoes without changing state. Linux robust
notifier compensation visits the successful callbacks in forward order,
subtracting `delta` and then dividing. All 16 dependent native cases retained
a residual even though both undo callbacks returned `NOTIFY_OK` and every
division was exact. Directly invoking the same inverses in reverse order
restored all 16 controls. Two-addition controls restored in either order.

## Root cause

For `delta=factor*quotient`, the forward undo sequence leaves
`initial+(factor-1)*quotient`. This is an order dependency, with neither a
failing compensator nor rounding required. Individually valid inverse
operations and successful returns are insufficient to establish restoration
of their composition on shared state.

## Options and trade-offs

Preserving native traversal retains Linux semantics and needs no new runtime
protocol, but cannot promise transaction rollback for dependent changes.
Reversing the two known inverses restores this fixture; automatically changing
Linux's notifier traversal would change the compiled program's behavior. A
component migration can instead stage changes privately or define an explicit
dependency-aware restoration protocol. Private staging costs storage and
publication work; restoration after visible effects needs more reasoning and
may retain aliases. None of these choices has measured BPF cost or stock
admission here. They belong to the stronger switching obligations in
[design](../../docs/design.md), not a compiler rewrite justified by this native control.

## Decision and rule location

Compilation must preserve the native notifier protocol. This counterexample
is not a reason to silently reverse Linux notifier traversal. Stronger
component migration or effect rollback needs explicit reasoning about which
effects depend on each other's changes. The two-callback reverse-order
control demonstrates this fixture's arithmetic; it supplies no general
ledger, concurrency protocol or rollback implementation.

[Analysis and raw path](../../experiments/proto/archive/runtime/notifier-dependent-inverses/analysis.md)
and [64 cases plus two summary records](../../experiments/proto/archive/runtime/notifier-dependent-inverses/measurements.csv)
document the measured transitions and timings. Raw is retained under
`results/px1-notifier-dependent-inverses-20261010a/`.

## Notice it early

Test compensators on one shared field with noncommuting effects, checking the
final state as well as each return. The linked analysis distinguishes the
reverse control's lock scope and instrumented intervals from an equivalent
native API implementation or general switch performance.

## Related lessons

[Independent-field rollback](px1-notifier-robust-rollback.md) tests a different
failure; [escaped replacement references](px1-rollback-published-reference.md)
show why restoring the owner alone does not restore exposed state.
