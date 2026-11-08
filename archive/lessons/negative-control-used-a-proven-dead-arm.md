# A negative control used a proven-dead select arm

The [NULL-check counter control/CSVs](../../experiments/v-verifier/NULL-CHECK-COST-20261015.md)
recurs at a call boundary: BPF optimization specializes away a deliberately
NULL formal, even with the original function marked noinline/weak. The test
then observes a NULL store in a zero-argument specialization, rather than the
intended checked call conflict. Preserve the frontend control and run only
SSA promotion before the pass under test; inspect the actual call operand.
The corrected conflict remains visible and inserts no always-trapping call
replacement. Initial optimized controls and the final11-control host result
remain in `results/v-null-check-cost-20261015/checks.tar.gz`; no execution is claimed.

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
source-type suite. [Analysis and CSV](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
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
refusing cycle-dependent pruning fits [design P2/P4](../../docs/design.md); these host
controls supply no stock admission or execution gain.

## Decision and rule location

Keep negative paths reachable under the actual source facts. The range rule
in [indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h)
retains all feasible PHI inputs and refuses cycle-dependent pruning.
The paired controls live in
[test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp).
This is test interpretation, not permission to discard a source path.

## Notice it early

The [SC caller-path comparison/CSV](../archive/experiments/sc-static-calls/CALLER-PATH-SPANS-20261011.md)
repeats the need to test the analyzed source facts. Its first unknown-input
negative changes a live call operand but leaves `Analysis::sourceInputs` with
the original bounded argument. That map intentionally retains pre-lowering
actuals, including calls redirected to specializations. The control therefore
still checks the bounded source call and fails its expected refusal. Updating
both records repairs the deliberate source mutation; unknown, escaped,
public, frozen, cyclic and callback alternatives remain negative boundaries.
Raw failed source/log and corrected controls:
`results/sc-caller-guards-20261011.tar.gz`. This is a test-state correction,
not evidence of a missing producer in product discovery.

The callback control also needs a native storage declaration: an unrelated
cast of a byte array does not make the array a callback object. The corrected
control separately tests native callback storage and a dominating alternative
effect view; both refuse the feasible callback write in the same raw record.

Trace the condition to the exact write block before labeling a select arm
unsafe. Compare the unchanged pass and new pass on the same fixture, then
retain independent unsafe and proved-safe controls rather than weakening
either expectation.

## Related lessons

[Dominance and self-use controls](dominance-self-use-control.md),
[allocated flexible-tail write spans](allocated-flexible-tail-write-span.md).
