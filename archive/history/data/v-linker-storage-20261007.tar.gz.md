# v-linker-storage-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-linker-storage-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v linker storage 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-RCU-STORAGE.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-STORAGE.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The two host storage-control cohorts each record 10,000 cases and zero differences; stock admission and KVM execution were not attempted.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-linker-storage-20261007/unit-fixed/summary.json` | `differences` | 0 |
| `v-linker-storage-20261007/verified-final-unit/summary.json` | `differences` | 0 |
| `v-linker-storage-20261007/unit-fixed/summary.json` | `host_cases` | 10000 |
| `v-linker-storage-20261007/verified-final-unit/summary.json` | `host_cases` | 10000 |
| `v-linker-storage-20261007/build.log` | `diagnostic` | tools/componentizer/idioms/linker_storage.cpp:32:37: error: variable has incomplete type 'SMDiagnostic' |
| `v-linker-storage-20261007/build.log` | `diagnostic` | 1 error generated. |


[Key extract](v-linker-storage-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 281 regular members; 156 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `630a0f33`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
