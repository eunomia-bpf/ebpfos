# Robust notifier compensation does not imply complete rollback

Linux's robust notifier API can report the original forward error while
partial callback changes remain. A compiler must preserve that protocol;
the component runtime's stronger rollback obligation needs its own argument.
[Native analysis](../../experiments/proto/archive/runtime/notifier-robust-rollback/analysis.md).

## What happened

On 2026-10-10, [50d94c4e](https://github.com/eunomia-bpf/ebpfos/commit/50d94c4efdf1c89ba9397e448dc64ae6bd485331)
published this independent-field experiment.

The [64-case native KVM prototype](../../experiments/proto/archive/runtime/notifier-robust-rollback/README.md)
used three callbacks that changed independent fields. Of 48 deliberately
failed forward calls, 30 kept state changes and 18 restored all fields.
Native robust notifier calls excluded the failing callback from compensation.
Its own field stayed changed in all 24 cases without local cleanup; cleaning
that callback's partial change was necessary for a fully restored outcome.

The compensation pass visited earlier callbacks in forward priority order,
not reverse order. Twelve compensation callbacks failed before undoing their
fields; four stopped a remaining compensator from being called. The outer
API still returned the original -EIO, while the actual failed compensator
returned -EBUSY. Six calls retained prior changes even though the failing
forward callback had correctly cleaned itself up.

See [analysis](../../experiments/proto/archive/runtime/notifier-robust-rollback/analysis.md) and
[CSV](../../experiments/proto/archive/runtime/notifier-robust-rollback/measurements.csv), citing
`results/px1-notifier-robust-rollback-20261010a/`. Blocking and caller-locked raw
chains matched all 32 paired combinations. All checks passed, including actual
callback before/after fields, return values, snapshots and final memory.

## Root cause

`notifier_call_chain_robust` sends the down action from the same head to
`nr-1` callbacks, excluding the failing forward callback. A stop result can
terminate compensation, but the wrapper returns the original forward result.
This explains the trace; it does not establish a Linux bug.
[Source explanation and actual fields](../../experiments/proto/archive/runtime/notifier-robust-rollback/analysis.md).

This is Linux's compensation protocol; its name and original failure result
do not certify that state returned to its old value. Compilation must preserve
that protocol, while stronger component-switch rollback needs reasoning about
partial effects and the inverses that actually succeed. These finite native
observations kept text/storage resident and used independent fields. They do
not establish inverse-order requirements for dependent effects or implement
an eBPF runtime, migration fix or generic rollback proof.

## Options and trade-offs

Treating the API name/error as a transaction saves analysis but contradicts
30 failed cases with retained state. Preserving native call order, partial
stores and error returns fits [Design Compilation](../../docs/design.md). Local cleanup
handles the failing callback's own effect, yet six such cases still need
successful earlier compensators. Stronger switching rollback needs explicit
effect/inverse reasoning, costing compiler/runtime effort. Reversing native
order would change Linux semantics; dependent inverses were not tested here.
The fixture's sub-microsecond intervals are instrumented native calls, not
compiled-runtime performance. [Options and limits](../../experiments/proto/archive/runtime/notifier-robust-rollback/analysis.md).

## Decision and rule location

[Design Switching/Runtime](../../docs/design.md) owns unchanged-old-version rollback.
The [prototype](../../experiments/proto/archive/runtime/notifier-robust-rollback/README.md)
records the native protocol without adding a product or verifier rule.

## Notice it early

Record every forward and compensation callback's before/after fields and
its own return, then compare final state with the outer return. Include local
partial cleanup and failed compensation. The [CSV](../../experiments/proto/archive/runtime/notifier-robust-rollback/measurements.csv)
retains the full 64-case matrix and separate derived totals.

## Related lessons

[Sleeping unregister](px1-notifier-sleeping-unregister.md),
[descendant effects](px1-release-work-descendant.md),
[switching model](switching-proof-scope.md).
