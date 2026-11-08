# u-population-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-population-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u population closures 20261007 experiment output.
Original experiment context: [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [POPULATION-CLOSURES.md](../../archive/experiments/u-imports/POPULATION-CLOSURES.md).

Recorded invocation/tool observation (`u-population-closures-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `pcpu_chunk_populated`, `pcpu_chunk_depopulated`, `__bitmap_set`, `__bitmap_clear`. Its summary records 4 compiled, 4 admitted, 1024 cases, 0 differences. Recorded scope: private unreserved chunk accounting, isolated and ordinary branches; allocation/page population/shared synchronization unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-population-closures-20261007/summary.json` | `compiled` | 4 |
| `u-population-closures-20261007/summary.json` | `admitted` | 4 |
| `u-population-closures-20261007/summary.json` | `cases` | 1024 |
| `u-population-closures-20261007/summary.json` | `differences` | 0 |
| `u-population-closures-20261007/counter-initialization-control/summary.json` | `compiled` | 4 |
| `u-population-closures-20261007/counter-initialization-control/summary.json` | `admitted` | 4 |


[Key extract](u-population-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 62 regular members; 61 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained for the historical replay/report inputs named by [closure-outcomes.json](../../../experiments/m2-busybox-set/closure-outcomes.json), [review-population-page.py](../../../experiments/m2-busybox-set/review-population-page.py). Those tools inspect the original member files; no new replay is being run.
