# Native definition parameters across return packing, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

C++ LLVM/libbpf rule `7895b485` retains native parameter types when internal
dispatch lowering changes only the return ABI. Paired stock KVM loads remain
**790 built / 22 accepted**, classes (a)/(b)/(c) **71/45/652** in both arms.
**Zero additional functions move past load or run composed.** The rule fixes
an observed metadata loss; it does not improve this cohort's execution metric.

The dispatch pass packs a result with an internal status. The arguments and
their original source descriptions remain unchanged, but the whole-function
LLVM signature no longer matches the native BTF prototype. Re-running type
analysis then discarded native parameter facts. LLVM API inspection locates
this loss after dispatch in `__get_file_rcu`, `__page_cache_release` and
`perf_event_mmap`. Candidate inspection confirms that their parameter facts
now survive the later type pass. These are diagnostics, not additional
execution claims.

The shared type pass recovers a definition's parameter contract independently
of its current return. It requires a unique native BTF FUNC with the actual
LLVM function name, an identically named original debug scope, unchanged
parameter count, matching physical argument ABI and matching source parameter
types. Missing source descriptions, declarations, variadic functions,
ambiguous symbols, native signature tags, changed layouts and integer scalar
arguments do not establish this contract. Return facts still require the full
native signature; a status aggregate is not treated as a native pointer return.

The experimental read consumer uses the same parameter analysis. It remains
opt-in and supplies only stock `bpf_rdonly_cast` read authority. Original raw
comparisons, stores and returned values remain. No trusted or writable pointer
authority is inferred. Kernel code, verifier semantics and budgets, and the
upstream classifier are unchanged. There is no source/IR text matching or ELF
rewriting, and no deleted product-path Python generator is restored or called.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-defined-args-6531-20261006.tar.gz](../../results/v-defined-args-6531-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#btf-definition-parameters).
