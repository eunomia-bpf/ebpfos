# Function-value dependencies in a compiler unit

Recorded from `results/sc-code-dependencies-20261010/`. SC compares a code-dependency collector against selected canonical `20261006-2d3e88d9f` roots, using the WK `132432` input context and saved base `969557a6d`. The [dependency changes](sc-code-dependencies-20261010.dependency-delta.csv) retain each named root, added function-value dependencies and old/new import observations. These are host compiler diagnostics, not new closure admission.

The [preparation observations](sc-code-dependencies-20261010.preparation.csv) retain passing initializer-cycle, alias, function-value, declaration and retention/debug-exclusion controls. A focused unit-context check reports an unused-kind miss, stable unit bytes, retained changed metadata and equal full IR/BPF ELF. Initial batch builds fail to find `bpf/btf.h`; corrected build logs are empty. No completed final batch assessment or KVM verdict is retained at this snapshot, so raw remains held for SC's publication.

Current assessment: initializer/function-value references can expose code dependencies beyond direct calls, and the saved diagnostic identifies an accounting difference. It does not establish successful dynamic dispatch, compiled closure, semantic equivalence under replacement or a WK gain. The producing lane's active source changes and final execution remain separate from this preparation record.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
