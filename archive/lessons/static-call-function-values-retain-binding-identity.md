# Static-call function values must retain the binding's identity

Rewriting direct calls does not translate a trampoline address returned,
stored in an initializer or passed to an updater. Replacing such an address
with the currently selected target would also collapse distinct bindings
that happen to select the same function. Linux's binding identity and its
mutable target are separate facts.

## What happened

On 2026-10-10 [e04638c33](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33)
published SC's C++ reference translation and controls inside LS's mixed
staged-file commit. Publication is not LS execution of SC's tests. The
[producer analysis and CSV](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md)
retain eight materialized source bodies and three rewritten bindings: APIC
read, scheduler switch and page allocation. Nine direct uses, one updater
operand and two initializer references translate. Four selected dependency
graphs replace trampoline names with binding entries; `ktime_get_with_offset`
is unchanged. This scoped check performs no target discovery or full run.

Host controls return/store binding values, retain compatible BTF prototypes
and keep two entries distinct even when both select xor. Successive compiler
selections xor/add/xor change callers and forwarding bodies while preserving
entry identity. Two BPF entries each emit one direct call and no CALLX; they
are not loaded. Incomplete/unpermitted selections refuse. LLVM 18.1.3 is
recorded; raw is `results/sc-binding-values-20261010.tar.gz`.
[Controls and evidence members](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md).

## Root cause

The old loop rewrote `CallBase` targets; constant users and other instruction
operands need the same binding translation. Inference from the patch: direct
call discovery alone cannot account for every function value. The new
`replaceAllUsesWith` translation runs after all binding rows exist, so an
initializer or candidate containing another binding reference is updated too.
The generated entry retains its source BTF prototype rather than requiring
a generated native FUNC. [Actual helper/pass/test patch](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33).

## Options and trade-offs

These alternatives are inferred. Leaving non-call values as native trampoline
addresses is less compiler work but leaves unavailable native code in the
compiled dependency graph. Substituting the selected function everywhere
shrinks forwarding code but loses distinct binding identity and future update
behavior. One typed address-bearing entry per binding preserves both; direct
call sites can bind to the selected target while function values retain that
entry. It requires reference translation, prototype/ABI preservation and
contract retention across replacement. The measured host code shape is no
runtime overhead or speed result.

The selected route fits [Design mutable bindings and indirect calls](../../docs/design.md):
all targets must be compiled and verified, with updates published through the
switching protocol. A generated forwarding body does not close an unresolved
target set, supply stock pointer authority or implement quiescence. Compiling
native eight-byte trampoline instructions or trusting native fallback would
conflict with the end state; neither was introduced by this repair.

## Decision and rule location

[binding.h](../../tools/componentizer/static_calls/binding.h) and the
[C++ pass](../../tools/componentizer/static_calls/pass.cpp) translate values
to typed entries and preserve source ABI on forwarding calls. The
[test](../../tools/componentizer/static_calls/test.py) checks non-call users,
distinct identities and repeated selection. The producer keeps WK gain and
KVM differential pending; runtime publication/grace periods are unimplemented.
[Design Safety](../../docs/design.md) owns those remaining obligations.

## Notice it early

Inspect all uses of the source function, including constants, returned values
and updater operands. Test two bindings choosing one target, then change one
binding repeatedly. Compare dependency graphs as well as emitted calls;
removing a trampoline name does not establish a closed compiled target set.
[Scoped observations](../archive/experiments/sc-static-calls/binding-values-20261010.csv).

## Related lessons

[Mutable target sets](static-call-bindings.md),
[read-only lookup](binding-lookup-interned-metadata-kind.md),
[contract loss on body replacement](delete-body-clears-binding-metadata.md),
[observed function-value ABI](observed-code-value-argument-abi.md).
