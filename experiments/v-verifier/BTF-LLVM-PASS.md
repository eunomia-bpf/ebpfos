# C++ matching-image BTF recovery (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The optional [LLVM pass](../../tools/componentizer/btf_type_pass.cpp) reads
native BTF through libbpf's C API and retains source layout descriptions
through pointer/integer conversions, exact field loads and container offsets.
It restores missing prototypes as normal LLVM debug types when the native
BTF and actual LLVM ABI agree. LLVM emits those types into BTF; the existing
defined-call ABI pass consumes them when constructing argument frames.
No removed Python generator, IR text edit or post-codegen rewrite is used.
The stock loader/checker and verifier limits are unchanged.

The regression checks emitted BTF against native BTF structurally, including
recursive pointers, qualifiers, pointer type tags, union layouts and
bitfields. Truncated pointers, unknown integers, mixed joins and ambiguous
union accesses are skipped. Unsupported parameter/member declaration tags
prevent prototype import. A stripped six-argument native fixture passes
through recovery and the committed ABI compiler and emits two pointer-typed
frame members at the actual native offsets. The metadata-only fixture has
identical executable bytes before and after recovery; a repeated pass emits
identical BTF. All LLVM verification checks pass.

Inputs are the 100 captured final IR modules from the preceding
`candidate-v3` trial, selected from all 101 class (a) rows of the pinned
1,031-function BusyBox cohort. `proc_self_get_link` has no captured final
module because the preceding compiler stopped at a memory intrinsic. These
diagnostic inputs already contain typed fentry wrappers, cuts, compatibility
data and ABI lowering from the old experiment; this is not a fresh complete
build of the unified product pipeline.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-btf-pass-20261005.tar.gz](../../results/v-btf-pass-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-llvm-pass).
