# Known bits do not retain the exact remainder interval

LLVM 18's `computeKnownBits` gives remainder modulo ten a maximum bit-pattern value of fifteen. Treating that maximum as the exact interval made the fixed-array pass add a second remainder when run again. The first repeat control failed; recognizing the existing constant divisor restored identical IR. This also leaves source remainders with an equal or smaller divisor unchanged.

## What happened

On 2026-10-10, [2ef57894](https://github.com/eunomia-bpf/ebpfos/commit/2ef57894) published the fixed-array rule and its corrected repeat control. The first host repeat inserted another remainder; final repeated IR matched. The [analysis and CSV](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md) cite raw `results/v-array-offsets-20261010/host-repeat-initial/` and `host-published/`, and confirm final outputs exactly match the executed bitcode. The separate KVM fixture's 4,096 matching pairs establish its bounded output comparison, not the host repeat's execution or a new Linux admission. [Repeat control](../../tools/componentizer/idioms/test_fixed_global_array_indices.py).

## Root cause

A known-bits maximum describes possible bit patterns, not the tight interval of a non-power-of-two remainder. Modulo ten needs four bits, whose unconstrained maximum is fifteen. The compiler used that coarse maximum to decide whether an earlier refinement already established the range. The [rule](../../tools/componentizer/idioms/fixed_global_array_indices.h) now separately recognizes an existing constant unsigned divisor no greater than the array extent.

## Options and trade-offs

Repeating the remainder is straightforward but adds redundant IR and can complicate later optimization and attribution. Recognizing the existing divisor is a small repair that keeps source values and stock semantics unchanged. A richer interval analysis could handle more expressions but costs compiler effort and needs its own overflow argument. A pass-order promise to run only once would conceal the observed failure rather than repair repeated lowering. No runtime speed comparison was measured; the repaired host control demonstrates stability, while the broader access-domain argument still limits which indices may be refined. [Rule and control scope](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md).

## Decision and rule location

The divisor check lives in [fixed_global_array_indices.h](../../tools/componentizer/idioms/fixed_global_array_indices.h); the repeat control lives in [test_fixed_global_array_indices.py](../../tools/componentizer/idioms/test_fixed_global_array_indices.py). It fits [design P2–P4](../../docs/design.md) without changing pointer authority, source memory effects or verifier rules.

## Notice it early

Run a lowering twice on a non-power-of-two extent, compare actual IR, and distinguish known bits from an exact arithmetic interval when reviewing range tests. The first repeated control caught this case. Additional divisor/width combinations are proposed coverage rather than a claim of a complete interval proof. [Failure and corrected controls](../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md).

## Related lessons

[Actual array access domain](fixed-array-access-domain-before-refinement.md), [callee bounds before masking](callee-return-bounds-before-masking.md), [unchanged IR versus bitcode serialization](noop-bitcode-roundtrip.md).
