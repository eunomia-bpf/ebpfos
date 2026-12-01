# Pointer-origin accounting: host controls and canonical subset

Raw: `results/u-pointer-origins-20261010/`.

The [producer analysis](../../archive/experiments/u-imports/pointer-origins-20261010.md) describes a C++ field-write accounting correction with LLVM 18.1.3. Canonical IR and BTF were read in place for the selected mutex, mm teardown, sorting, BPF list/hash, red-black tree and no-fault-copy bodies. [Commands](u-pointer-origins-20261010.commands.csv) and [identity](u-pointer-origins-20261010.identity.csv) retain preparation, inputs and failed attempts. There was no KVM run, kernel change, whole-image compilation or read-side promotion.

The old host control mistakenly counted a select joining a non-null source argument and an integer poison address as entirely non-null source pointers. The [control facts](u-pointer-origins-20261010.control-facts.csv) preserve the before/after failure and passing final matrix. The corrected SSA-origin analysis follows selects, PHIs, GEPs and freezes, distinguishes integer addresses, and refuses unproved loads, calls, cycles, unknown aliases, partial/bulk/assembly writes and external initialization. Effective nullability stayed true in the counterexample, so the erroneous candidate count was not an unsafe verifier admission.

The [canonical field facts](u-pointer-origins-20261010.field-facts.csv), [stored-value obligations](u-pointer-origins-20261010.pointer-obligations.csv) and [write sites](u-pointer-origins-20261010.write-sites.csv) retain the bounded subset. They show poison-address writes and the sorting NULL link without promoting a field. Raw scalar output is byte-identical before and after; pointer destination authority spans match, while the value obligation becomes more precise. These are selected bodies, not complete closures, and conservative unknown-writer counts do not count independent verifier failures.

The raw tables use literal backslash-t separators. The retained C++ writer supplies their named schema; the adjacent extracts decode only that separator and preserve empty cells. The first test failed on the poison-select candidate, and the first corrected build used the nonexistent LLVM 18 `IntToPtrOperator` class. The successful source uses `Maintainer::getOpcode()` for instructions and constant expressions. Both diagnostics remain in the command and observation extracts.

The conclusion remains an accounting improvement, not a construction/publication proof or evidence that NULL checks can be removed. The [existing nullable-destination lesson](../../lessons/nullable-reload-is-not-a-valid-write-destination.md) records the same origin trap and LLVM API correction. Separate native list/tree observations do not supply verifier pointer permissions.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
