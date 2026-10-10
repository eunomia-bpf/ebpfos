# v-type-contract-audit-2d3e88d-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-type-contract-audit-2d3e88d-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v type contract audit 2d3e88d 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CONTRACT-AUDIT.md](../../../experiments/v-verifier/TYPE-CONTRACT-AUDIT.md).

Recorded invocation/tool observation (`v-type-contract-audit-2d3e88d-20261007/_copy_from_user-mc.log`):

0.	Program arguments: opt-18 -load-pass-plugin .build/v-type-closures/closure_asm.so -passes=v-closure-asm,verify .build/v-type-closures/contract-selected.bc -o .build/v-type-closures/contract-lowered.bc

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-type-contract-audit-2d3e88d-20261007/test-audit.log` | `diagnostic` | PASS: source tag order, pointer levels, actual per-CPU slots, unknown/unreachable controls, asm retention, projection-storage correction, repeatability and invalid BTF |
| `v-type-contract-audit-2d3e88d-20261007/_copy_from_user-mc.log` | `diagnostic` | LLVM ERROR: unsupported closure instruction; original asm retained |
| `v-type-contract-audit-2d3e88d-20261007/_copy_from_user-mc.log` | `diagnostic` | 0.	Program arguments: opt-18 -load-pass-plugin .build/v-type-closures/closure_asm.so -passes=v-closure-asm,verify .build/v-type-closures/contract-selected.bc -o .build/v-type-closures/contract-lowered.bc |
| `v-type-contract-audit-2d3e88d-20261007/memdup_user-source.tsv` | `rows` | 0 |
| `v-type-contract-audit-2d3e88d-20261007/strndup_user-source.tsv` | `rows` | 0 |
| `v-type-contract-audit-2d3e88d-20261007/check_zeroed_user-mc.log` | `diagnostic` | LLVM ERROR: unsupported closure instruction; original asm retained |


[Key extract](v-type-contract-audit-2d3e88d-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 69 regular members; 56 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `630a0f33`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
