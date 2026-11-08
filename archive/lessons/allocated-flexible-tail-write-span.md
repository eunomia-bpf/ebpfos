# Flexible-tail layout does not establish allocation capacity

A zero-length BTF array describes its element layout, but not how many bytes
an actual allocation holds. Callback-effect analysis needs both facts before
classifying a complete write; otherwise a data-looking span could conceal
overlapping callable storage. [Measured source analysis](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).

## What happened

On 2026-10-10, [5c5360bb](https://github.com/eunomia-bpf/ebpfos/commit/5c5360bb)
added generic acyclic PHI path facts, checked scalar allocation arithmetic and
native flexible-tail span traversal. In canonical `tracepoint_add_func`, these
facts establish a 64-byte initial allocation and a 24-byte copy plus eight-byte
NULL terminator. The terminator remains attributed to erased
`struct tracepoint_func.func` callback storage; it is not excluded as data.
Two other sentinel spans remain unresolved.
[Analysis and 33-record CSV](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).

The selected four-function source check retains 30 stores/memory intrinsics,
unchanged 28 summaries and identical printed IR. Leading APIC/clock bindings
reach 8,922/8,917 compiled closures but retain other unknown writers/updates.
WK's completed 2,856 own-body/2,650 closure totals do not change. Raw
`results/sc-allocated-tails-20261010.tar.gz` retains the C++ probe, before/after
CSV, build and control logs. These are host source checks; KVM differential
execution, scoped admission and a changed-rule whole-image delta are pending.
[Published limits](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).

## Root cause

The previous unresolved span lacked an allocation bound, even though native
views supplied the element stride. The new argument uses a dominating
same-function allocation with an `allocsize` contract, nonnegative offset,
nonwrapping size/address arithmetic and enough minimum capacity for the full
write. Every actual source/effect view constrains the result. Acyclic path
facts may eliminate impossible PHI inputs; a condition from a control-flow
cycle cannot identify which earlier value was selected.
[Implementation](https://github.com/eunomia-bpf/ebpfos/blob/5c5360bb/tools/componentizer/static_calls/indirect_calls.h).

## Options and trade-offs

Treating an element stride as capacity is cheap but can admit a span beyond
the Linux allocation. Ignoring NULL writes would hide callback clearing and
change registration effects. Keeping all such spans unknown is conservative
and adds no runtime cost, but leaves target sets open even for recoverable
source facts. The chosen allocation/path analysis costs compiler work while
leaving Linux bytes and memory operations unchanged. It supports terminal
zero-length tails with a complete prefix and positive element stride; missing
contracts, shifted views, malformed layouts, overruns and callback overlays
remain protected. No runtime performance or stock-verifier gain was measured.
[Controls](https://github.com/eunomia-bpf/ebpfos/blob/5c5360bb/tools/componentizer/static_calls/test_object_types.cpp).

This fits [design Compilation, Verification and Components](../../docs/design.md):
derive effects from source facts, preserve callback storage and close all
targets before verified publication. It grants no pointer or write authority
and supplies no runtime-checked fallback.

## Decision and rule location

[indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h)
owns this source-span analysis, exercised by
[test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp).
[Function-pointer calls](../history/idioms/function-pointer-calls.md) owns target/effect
closure; [implementation.md](../../docs/implementation.md) owns the required whole-image
admission comparison. Recovering one callback-bearing span is a prerequisite,
not an admission or a proof that its binding is closed.

## Notice it early

Record layout, allocation origin, minimum size, offset and full write width
separately. Test both `allocsize` operands, wrapping products, missing contracts,
overlapping callback views and cyclic predicates. Keep unchanged IR and open
writer sets in the report so better attribution cannot be mistaken for new
executed or verified code.

## Related lessons

[NULL stores and callback spans](null-store-does-not-resolve-callback-span.md),
[array member bounds versus allocation](array-member-bounds-versus-allocation.md),
[a proven-dead negative arm](negative-control-used-a-proven-dead-arm.md),
[BTF union member offsets](btf-union-members-start-at-zero.md),
[LLVM scoped overflow enums](llvm-overflow-result-is-a-scoped-enum.md).
