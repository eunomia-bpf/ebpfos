# A negative control used a proven-dead select arm

A negative needs a feasible unsafe path. An oversized select arm cannot
establish a write-bound failure when the same source condition proves that
arm dead at the write.

## What happened

On 2026-10-10, [5c5360bb](https://github.com/eunomia-bpf/ebpfos/commit/5c5360bb)
retained both the unchanged-pass baseline and the extended-pass failure.
The existing source-effect control selected an oversized memset length with
the same condition that controlled its loop. At the exit block that condition
is false, so only the four-byte length reaches the store. Extending source
range propagation exposed the control's mistaken expectation of an unknown
write. The unchanged pass passed; the extended pass failed local assertion 16.

The control now uses an independent input for the oversized arm and separately
checks the proven-small select. Both pass, together with the complete existing
source-type suite. [Analysis and CSV](../../experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
Raw: `results/sc-allocated-tails-20261010.tar.gz`
(`old-tests-new-pass.log`, `baseline-controls.log`, `controls-final.log`).
These are host compiler controls, not execution or admission evidence.

## Root cause

The assertion expected an unknown write even though the loop exit proved a
four-byte length. Improved range propagation exposed that mistaken expectation;
it did not establish a compiler regression. The independent condition restores
a feasible oversized alternative. [Source changes](https://github.com/eunomia-bpf/ebpfos/blob/5c5360bb/tools/componentizer/static_calls/test_object_types.cpp).

## Options and trade-offs

Disabling path facts would preserve the old assertion with little effort but
retain avoidable unknown effects. Deleting the negative would lose coverage
of unbounded writes. An independent input for the unsafe arm, plus a separate
proved-small positive, tests both behaviors with modest fixture effort and
no emitted Linux-code or runtime change. Retaining all feasible arms and
refusing cycle-dependent pruning fits [design P2/P4](../design.md); these host
controls supply no stock admission or execution gain.

## Decision and rule location

Keep negative paths reachable under the actual source facts. The range rule
in [indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h)
retains all feasible PHI inputs and refuses cycle-dependent pruning.
The paired controls live in
[test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp).
This is test interpretation, not permission to discard a source path.

## Notice it early

Trace the condition to the exact write block before labeling a select arm
unsafe. Compare the unchanged pass and new pass on the same fixture, then
retain independent unsafe and proved-safe controls rather than weakening
either expectation.

## Related lessons

[Dominance and self-use controls](dominance-self-use-control.md),
[allocated flexible-tail write spans](allocated-flexible-tail-write-span.md).
