# Typed PTE update: failed volatile aggregate assignment

Raw: `results/px3-page-table-typed-update-20261010-01/`.

Clang 18.1.3 rejects whole-struct assignment to the volatile `Pte` object because the implicit C++ assignment operator is not volatile-qualified. The [measurement extract](px3-page-table-typed-update-20261010-01.measurements.csv) and [commands](px3-page-table-typed-update-20261010-01.commands.csv) retain the failed host preparation. No KVM execution or verifier load followed this attempt.

The [producer analysis](../../../experiments/proto/archive/native-abi/page-table-typed-update/analysis.md) separates this failure from the [successful field-store retry](px3-page-table-typed-update-20261010-02.md). The repair assigns the volatile 64-bit field, preserving the intended full-width PTE write; it changes no product kernel or verifier. The [existing mapping lesson](../../lessons/page-table-type-does-not-prove-mapping.md) retains this preparation failure and the distinct mapping obligations. The conclusion remains a C++ diagnostic, not a failed native mapping or BPF execution.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
