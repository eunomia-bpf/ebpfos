# Debug intrinsics inflated the callable-target count

A compiler control that counts every LLVM `CallBase` as a dispatch target also counts debug intrinsics. Its assertion can fail even when the generated callable targets are correct.

## What happened

On 2026-10-10 [ae317c9d3](https://github.com/eunomia-bpf/ebpfos/commit/ae317c9d3f69611e12a51884d9e2d6ef178958ae) corrected the existing SC control. The [report and adjacent CSV](../archive/experiments/sc-static-calls/MERGE-DISPATCH-20261010.md) compare the old unresolved call with the compatible three-target dispatcher, an incompatible prototype and a raw-address observer. Raw `results/sc-merge-dispatch-20261010.tar.gz` retains the original assertion in `control-first.log`. The [C++ check](../../tools/componentizer/indirect_calls/test_read_residences.cpp) now excludes `IntrinsicInst` when counting callable dispatcher targets; it checks three direct targets and three switch cases. All four terminal controls and the existing suite pass. This is host compiler testing, not stock admission or guest execution.

## Root cause

LLVM debug-value intrinsics are `CallBase` instructions too. The broad instruction class answered whether an instruction had call structure, whereas this assertion needed the narrower callable-target population. The initial count failure and the separate metadata-iterator build failure are retained independently in [the iterator lesson](named-metadata-iterator-yields-pointer-values.md).

## Options and trade-offs

Excluding intrinsics in this callable-target check preserves debug information and checks the actual intended dispatch structure. Stripping debug metadata before testing could hide description regressions and change the input. Treating every intrinsic as a callable target would create false failures and misstate closure. Explicit filtering needs awareness of the requested population; it does not justify ignoring effectful intrinsics in general call/effect analysis. Linux semantics, stock acceptance and product runtime speed are unchanged by this host assertion fix. [Design typed calls and compilation](../../docs/design.md) requires complete real calls and effects, not inflated diagnostic counts.

## Decision and rule location

The narrow filter lives in [the C++ dispatcher control](../../tools/componentizer/indirect_calls/test_read_residences.cpp). No product call-discovery exemption or additional repository gate is introduced.

## Notice it early

Print the exact instructions counted by a failed structural assertion and distinguish debug intrinsics from callable bodies. Check the same debug-bearing control rather than removing metadata to make the number fit.

## Related lessons

[Named-metadata pointer iteration](named-metadata-iterator-yields-pointer-values.md), [unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md), [debug ownership](cloned-retained-debug-scopes.md).
