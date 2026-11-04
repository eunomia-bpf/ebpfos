# Original-function scope in the frozen replay

Raw: `results/wk-20261011T045218Z/compiler-scope/`; source records are the parent run's `functions.tsv.gz` and completed `rows/` (later `rows.zip`). [CSV extract](wk-20261011T045218Z-compiler-scope.csv). This host readback starts no compiler or guest and establishes no admission, closure-complete or completed latency. The [whole replay analysis](wk-20261011T045218Z.md) remains separate.

The frozen single-plugin replay has completed independent compilation: **15,578 original bodies and 262 auxiliary bodies**, identical to the baseline's compilation counts. The original denominator is 20,965; prepared inventory contains 21,360 entries. Whole-image KVM results and timing remain pending at this observation.

An initial read-only diagnostic incorrectly treated prepared IDs below 20,965 as original functions, yielding 15,579 original and 261 auxiliary emissions. Generated assembly functions occupy existing positions in the prepared inventory, so its numeric prefix is not the original cohort. Joining by the actual original-name inventory finds 36 wrongly classified functions (18 in each direction) and corrects that one-body difference. The raw original census, all 36 named records and the calculation are retained compressed. A separate complete name-join readback agrees at 15,578/262. The production reporter already joins original names and was not changed; the incorrect prefix totals were never published as WK results. This recurrence changes neither the compiler nor the verifier.

The CSV retains the wrong diagnostic totals, corrected totals and every misclassified function. No payload is removed by this control.
