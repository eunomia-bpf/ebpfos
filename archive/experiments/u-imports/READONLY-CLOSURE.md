# Read-only native call closures

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ cut now computes a read-only, non-sleeping effect summary through
direct calls. A body enters the worklist only when it has no stores, atomics,
volatile accesses or effectful intrinsics. A caller is proven after every
distinct callee is proven. Unknown callees, indirect calls and recursive
cycles never enter the worklist. The regression covers repeated calls, a
local helper without a native BTF entry, a deeper caller, effectful and unknown
dependencies, indirect calls, and both self and mutual recursion.

This supplies the existing import generator's read-only argument check.
It does not infer a returned reference's lifetime, a buffer's size, or an
unproven caller's pointer type. Those stock-verifier checks remain in place.

On the canonical `6531fb1b5` /1,006-function cohort, the body summary grows
from 2,027 to 2,169 matching native/BTF names. Five further imports become
eligible: `auxiliary_match`, `pnp_bus_match`, `serial_base_match`,
`serio_bus_match` and `ebpfos_effect_kfunc_filter`. Their 83 static binding
edges reach 26 roots. These are candidate edges, not dynamic native calls.
Ten other imports progress to their existing buffer-size/type barrier.

The matching image includes both this rule and the previous pure-intrinsic
rule (`e2cb8aa7`): 172 selected native imports and four context wrappers,
versus the control's 164 and four. The standard COMMON hook contains 77 other
IDs, giving 253 within the unchanged 256-entry bound. No kernel source or
verifier rule changes in this experiment. The generated imports and context
includes are byte-identical to the candidate image's build inputs.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/r-unified-6531-20261006.tar.gz](../../results/r-unified-6531-20261006.tar.gz), [results/u-readonly-closure-20261006.tar.gz](../../results/u-readonly-closure-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#readonly-closure).
