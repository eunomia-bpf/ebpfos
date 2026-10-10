# v-whole-fences-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-whole-fences-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v whole fences 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md).

Recorded invocation/tool observation (`v-whole-fences-20261007/differential/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Historical scan: 20,965 functions, 374 lowered barriers in 223 functions and no stock-admission run. The separate host unit has 200,000 pairs and zero differences, with no stock/KVM claim. The private two-function segmented-list guest control records 2,048 cases and zero differences; it does not establish whole-image admission or a complete RCU protocol.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-whole-fences-20261007/unit/summary.json` | `differences` | 0 |
| `v-whole-fences-20261007/differential-exec/summary.json` | `compiled` | 2 |
| `v-whole-fences-20261007/differential-exec/summary.json` | `admitted` | 2 |
| `v-whole-fences-20261007/differential-exec/summary.json` | `cases` | 2048 |
| `v-whole-fences-20261007/differential-exec/summary.json` | `differences` | 0 |
| `v-whole-fences-20261007/unit/summary.json` | `host_paired_cases` | 200000 |


[Key extract](v-whole-fences-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 164 regular members; 101 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `630a0f33`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
