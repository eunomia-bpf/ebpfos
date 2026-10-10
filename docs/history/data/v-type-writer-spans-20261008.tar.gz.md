# Type writer spans: retained evidence

Raw: `results/v-type-writer-spans-20261008.tar.gz`. [Key CSV](v-type-writer-spans-20261008.tar.gz.001.csv) preserves saved commands, diagnostics and observations; [table review](v-type-writer-spans-20261008.tar.gz.table-review.csv) preserves the complete unnamed table, source lookup, saved comparisons and prior technical report. This review launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Recognize source bitfield writer spans while preserving nullable storage and source ABI | Original CORE admission unmeasured | Initial and compatible `v_bitfield_outputs` saved guest comparisons each pair 4,096 cases with zero differences. |

## Current result and open problems

Saved LLVM 18.1.3 checks retain source ABI, executable bytes and NULL semantics, exclude pointer-overlapping, const and tagged layouts, and preserve idempotence. Early diagnostics did not test one-body extraction; later compatible/product/regression checks did. The early missing `P_X86_TABLE` failure and incomplete `llvm::Module` build diagnostic remain in the extracts.

Saved whole-image LLVM verification is a historical host diagnostic. Original `ptrace_fill_bp_fields` retains source ABI and executable bytes and reaches BPF codegen; its admission and execution remain unmeasured. Unchanged parameter-tag totals do not measure contract strength. Stock limits remain unchanged. The two saved comparisons are distinct cohorts and establish only their bounded inputs, including conditional writes, unchanged high fields, wrapping middle fields and large inputs.

The unnamed `changed-contracts.tsv` remains unresolved. Its saved build argv names `.build/v-type-writer-spans-20261008/bitfield-contracts.cpp`, but that source is absent from the archive and the current named build directory. Numeric or type-like cells cannot supply column authority. The table review retains every cell by position and explicitly preserves this limitation.

## Retention

The published [INDEX](INDEX.md) records raw removed after push `7dfc970a` by concurrent cleanup. The schema remains unresolved. The table review preserves every positional cell and the build argv; no raw reread or recovery of the missing producer can now be promised. Saved comparison/check data remains available in both CSVs.
