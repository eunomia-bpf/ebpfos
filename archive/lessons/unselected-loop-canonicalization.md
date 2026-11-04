# Canonicalizing unselected loops broke a later field proof

A valid LLVM normalization can regress later source-field analysis if that analysis does not follow the new pointer SSA shape. Running loop canonicalization on every function changed bodies outside the intended finite-effect transformation and broke an already useful proof.

## What happened

On 2026-10-09 [5fc3112f](https://github.com/eunomia-bpf/ebpfos/commit/5fc3112f) moved LoopSimplify/LCSSA from the unconditional pass pipeline to exact selected effect loops, and ran cleanup only after actual unrolling. The [U record](../history/2026-10-10-u-imports-rounds.md#status) traces `rcu_segcblist_advance` to pointer PHIs introduced without unrolling. A paired frozen-type-pass stock KVM control restored named admission; separate native/eBPF KVM reported 4,096 pairs with zero differences, 14 observations and three windows. Raw: `results/u-loop-normalization-20261009.tar.gz`.

Current WK type recovery could also admit the old loop variant, so the record claims no exclusive whole-image gain. The unrelated pointer-loop host control remains identical under LLVM diff. This lane did not repeat those checks.

## Root cause

Unconditional canonicalization changed the pointer-origin representation consumed by a later field-write proof, despite no selected source-effect loop being transformed.

## Options and trade-offs

Normalizing all loops simplifies upstream pass assumptions but can disturb downstream proof shapes and trigger unrelated cleanup. Supporting every legitimate SSA form in the field analysis is a broader long-term repair with more analysis effort. Canonicalizing only selected exact loops and cleaning up only after real unrolling is a smaller fix that preserves unrelated bodies and existing semantics. Exact unrolling may increase code size; neither arbitrary bounds nor stronger pointer authority is justified. P2/P3/P4 keep the compiler generic and stock verifier unchanged.

## Decision and rule location

The finite-effect pass owns selective canonicalization; [design Compilation](../../docs/design.md) requires faithful generic lowering and [implementation lane rules](../history/2026-10-25-implementation-before-organization.md) require regression repair before new rules.

## Notice it early

Include a pointer loop that does not match the idiom, compare its IR before/after, and test the downstream field contract as well as LLVM validity.

## Related lessons

[regressions before new rules](regressions-before-new-rules.md), [loop scalar range](loop-scalar-range.md), [pointer roundtrip origin](pointer-roundtrip-origin.md).
