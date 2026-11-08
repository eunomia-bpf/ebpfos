# sc-private-index-preconditions-20261010.tar.gz

Raw: `results/sc-private-index-preconditions-20261010.tar.gz`. Date, storage and raw availability: [inventory](INDEX.md).

The [committed source-query report](../../archive/experiments/sc-static-calls/PRIVATE-INDEX-PRECONDITIONS-20261010.md) analyzes a withheld literal-null guard change and the private inputs to `adjust_scalar_min_max_vals`. C++ probes use LLVM 18.1.3 and libbpf metadata against canonical IR/BTF referenced in place; they run no image compilation, verifier or KVM.

The [named writer CSV](sc-private-index-preconditions-20261010.tar.gz.writer.csv) resolves both headerless query tables from the archive's `writer.cpp`: instruction ordinal, write size in bytes, data-only predicate, known write-span predicate and code-field count. The tables agree exactly. Their unresolved writes remain unresolved; an actual record pointer loaded through an indexed array loses the source identity needed for span recovery. A formal helper type cannot replace missing private-input facts.

The original CSV retains unchanged before/after source summaries, repeated query agreement, compiler commands and the withheld patch. The guard candidate changes no selected source summary and its printed IR remains identical, so product code was reverted. This is host analysis with no admission, executed callback or WK gain. The directory snapshot and archive record the same experiment; current availability stays in the index. This review streamed selected text, ran no compiler or guest and copied no canonical input.

CSV extracts: [sc-private-index-preconditions-20261010.tar.gz.001.csv](sc-private-index-preconditions-20261010.tar.gz.001.csv), [sc-private-index-preconditions-20261010.tar.gz.writer.csv](sc-private-index-preconditions-20261010.tar.gz.writer.csv).

Reader inspection version: 9.
Table format revision: 2.
