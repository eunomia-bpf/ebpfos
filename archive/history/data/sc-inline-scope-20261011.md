# sc-inline-scope-20261011: partial inline regression diagnostic

Raw `results/sc-inline-scope-20261011/` captures a host-only LLVM 18 investigation of compilation losses using completed WK selections and canonical IR/BTF read in place. The [query status](sc-inline-scope-20261011.query-status.csv) retains the selected functions and actual empty baseline/candidate output streams at this inspection. The generic [log extract](sc-inline-scope-20261011.001.csv) preserves the InlineFunction/CloneAndPrune/ValueHandle backtrace and host callback/static-call controls. Empty queries supply no before/after equivalence or recovered-compilation result.

This is a partial diagnosis; the crash cause and final compiler repair are not established by these retained streams. Source snapshots preserve relative include layout. No compiler or guest was launched for this review, and no KVM/admission/closure gain follows from host control success. Its conclusion remains provisional; raw stays held for the completed producer assessment rather than turning an incomplete diagnostic into an outcome.

CSV extracts: [sc-inline-scope-20261011.001.csv](sc-inline-scope-20261011.001.csv), [sc-inline-scope-20261011.query-status.csv](sc-inline-scope-20261011.query-status.csv).

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
