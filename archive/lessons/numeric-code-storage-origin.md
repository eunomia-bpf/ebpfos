# Integer address operations erased a callback-storage refusal

A pointer represented as integer bits can still select storage that carries code addresses. Losing its exact pointer type must not erase the conservative refusal that prevents an unresolved callback write from being classified as ordinary data.

## What happened

On 2026-10-10 [b8ea8c0a](https://github.com/eunomia-bpf/ebpfos/commit/b8ea8c0a) reproduced the omission through integer arithmetic and narrowing casts. A retained native declaration made the decoded address appear data-only with an empty callback domain, although the original allocation carried an unaligned code-address store. The C++ effect walk now follows numeric casts and binary operands to retain that refusal. It does not recover pointer identity or a callee set.

The focused six-writer comparison retained all 217 store and 587 pointer-value rows; 77 stores remained unresolved. Clean storage controls and the existing static/indirect compiler controls passed. No target set closed and no KVM execution or admission gain was claimed. Evidence: [SC report](../archive/experiments/sc-static-calls/STATUS.md), `results/sc-integer-address-erasure-20261010.tar.gz` (`baseline-control.json`, `final-control.json`, `checks.json`, frozen sources and compiler logs).

## Root cause

The storage-effect traversal handled pointer-derived addresses and merges but stopped at numeric representation changes. The native pointee description consequently overrode an unresolved whole-object code-transport effect.

## Options and trade-offs

Trusting the decoded native type is cheap but repeats the observed unsafe exclusion. Recovering exact pointers through arbitrary numeric operations needs a much stronger analysis and cannot be assumed after narrowing. Retaining a conservative storage mark through operands costs analysis and may refuse more cases, but preserves the unknown effect without inventing access authority. More precise range/value-flow reasoning could recover safe exclusions with additional effort. This fits [Design closed indirect target sets and P3/P4](../../docs/design.md); it changes no stock-verifier rule and establishes no runtime performance improvement.

## Decision and rule location

`static_calls/indirect_calls.h` retains code-storage marks across these operations. The [function-pointer idiom](../history/idioms/function-pointer-calls.md) owns complete effect/target analysis. Numeric origin tracking remains a refusal mechanism, not typed pointer recovery or general target closure.

## Notice it early

Test pointer-to-integer round trips, arithmetic cancellation, narrowing/widening and mixed marked/clean operands. Inspect both reported data spans and callback domains; an empty domain must not result solely from losing the source representation.

## Related lessons

[Derived callable storage](callable-storage-derived-pointers.md), [integer-field observations without pointer authority](integer-field-address-bits-versus-pointer-authority.md), [array-member bounds](array-member-bounds-versus-allocation.md), [pointer round-trip origin](pointer-roundtrip-origin.md), [declaration dominance control](dominance-self-use-control.md).

The [integer union initializer repair](../experiments/v-linking/l9/integer-initializers/analysis.md)
finds a narrower identity loss in holder discovery. Clang represents a callback
initialized through a union's integer member as a pointer-to-integer constant;
the previous initializer walk lost its operations holder. The same reader now
retains a complete pointer-width conversion only at a declared callable cell,
using the existing source-field paths and actual function operand. Plain
integer address storage still follows its original callers. This recovers an
exact initializer binding, not target sets through arbitrary arithmetic or
mutable runtime stores. The focused controls and per-view publication regression
are recorded separately from the earlier conservative effect-origin repair.
