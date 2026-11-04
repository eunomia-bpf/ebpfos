# Full-window adjusted pointer access, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The compiler now retains the scalar offset bound across private descriptor
reloads. The complete original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust` and `bpf_dynptr_data` closure admits with unchanged stock
verifier rules and limits. **2,048 paired KVM cases, forty-word states and
448 adjusted-view byte reads match separate native source execution, with
zero differences.** The original 64-byte backing and `64 - base` logical
window remain. No kernel or verifier change is involved.

[`private_scalar_ranges.cpp`](../../tools/componentizer/idioms/private_scalar_ranges.cpp)
analyzes a disposable copy of a private, acyclic direct-call closure. LLVM
inlining and SROA recover stored scalar values in that copy; analysis markers
observe each original simple integer load in every copied caller context.
KnownBits, LazyValueInfo and actual dominating source comparisons supply
common facts. The emitted source bodies and ordinary calls remain separate.

For the adjusted offset, independent bounds only establish `base <= 15`
and `start <= 64`, allowing the sum up to 79. The generic affine rule instead
uses `start <= end <= size` and `size = 64 - base` to recover a maximum of
64. It expands arithmetic only where unsigned LLVM ranges prove no wrapping,
retains source-refined select/PHI relations and redundant flag masks, and
leaves unsupported expressions independent. Checked analysis arithmetic
rejects overflow. Every copied load context contributes to the bound.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-dynptr-full-access-20261007.tar.gz](../../results/v-dynptr-full-access-20261007.tar.gz), [results/v-dynptr-full-access-canonical-20261007.tar.gz (record)](../../archive/history/data/v-dynptr-full-access-canonical-20261007.tar.gz.md), [results/v-dynptr-full-access-20261007-control.tar.gz (record)](../../archive/history/data/v-dynptr-full-access-20261007-control.tar.gz.md), [results/v-private-scalar-coupled-tests-20261007-final.tar.gz (record)](../../archive/history/data/v-private-scalar-coupled-tests-20261007-final.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-dynptr-access).
