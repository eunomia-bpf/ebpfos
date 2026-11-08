# Original population accounting closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Four compiled / four stock-admitted / four running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.

`pcpu_chunk_populated` → `__bitmap_set` and `pcpu_chunk_depopulated` →
`__bitmap_clear` form the complete original direct-call closure. Both callers
are M2's small field/global-write deficits. Two bookkeeping bodies are new;
the bitmap bodies repeat in this distinct caller context.

Existing C++ component linking follows LLVM operands to retain the actual
`pcpu_reserved_chunk`, `pcpu_nr_populated` and `pcpu_nr_empty_pop_pages`
definitions and initializers. Without these definitions, the compiler refuses
the source globals with `global write has no exact source storage contract`;
there is no external address or fallback. The field-contract analysis records
**twelve original writes**: four chunk-member, four global, and four symbolic
bitmap stores. It grants neither ownership nor bounds from the declaration.
`llvm-diff-18` reports no instruction differences between extracted source
and its prepared component. Source calling conventions/visibility are
normalized consistently in both arms; source algorithms remain unchanged.

The source BTF chunk occupies 128 bytes; its zero-length `populated` tail begins
at 120. The caller supplies 160 bytes, so four bitmap words occupy 120–151.
The stock verifier follows this actual allocation through the unchanged
subprogram calls, including full-word loops, tail masks and zero-length paths.
No fabricated tail extent or permissions are added. Stock map allocation
bounds do not establish isolation between every C subobject in that map.

No product generator, source/IR text rewrite, per-function lowering,
native kfunc registration, argument helper, code substitution, staged object
copy or kernel change is introduced. C++ produces code; Python only orchestrates
and reports the pilot. The transitional removal remains delivered in
`a2df0567`; its [inventory](../../history/2026-10-06-transitional-removal.md)
and clean kernel pin remain unchanged.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-population-closures-20261007.tar.gz](../../results/u-population-closures-20261007.tar.gz), `results/u-population-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#population-closures).
