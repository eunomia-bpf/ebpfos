# m2-refcount32-source-evidence-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-refcount32-source-evidence-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 refcount32 source evidence 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

Recorded invocation/tool observation (`m2-refcount32-source-evidence-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `refcount_dec_if_one`, `refcount_warn_saturate`. Its summary records 2 compiled, 2 admitted, 1024 cases, 0 differences. Recorded scope: private counter protocol only; ownership/destruction/concurrency unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-refcount32-source-evidence-20261007/summary.json` | `compiled` | 2 |
| `m2-refcount32-source-evidence-20261007/summary.json` | `admitted` | 2 |
| `m2-refcount32-source-evidence-20261007/summary.json` | `cases` | 1024 |
| `m2-refcount32-source-evidence-20261007/summary.json` | `differences` | 0 |
| `m2-refcount32-source-evidence-20261007/producer-summary.json` | `compiled` | 2 |
| `m2-refcount32-source-evidence-20261007/producer-summary.json` | `admitted` | 2 |


[Key extract](m2-refcount32-source-evidence-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 48 regular members; 43 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8bc235a3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
