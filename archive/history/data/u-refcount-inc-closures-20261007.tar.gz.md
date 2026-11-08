# u-refcount-inc-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-refcount-inc-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u refcount inc closures 20261007 experiment output.
Original experiment context: [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [REFCOUNT-INC-CLOSURES.md](../../archive/experiments/u-imports/REFCOUNT-INC-CLOSURES.md).

Recorded invocation/tool observation (`u-refcount-inc-closures-20261007/final/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `refcount_inc.3570`, `refcount_dec_if_one`. Its summary records 2 compiled, 2 admitted, 1024 cases, 0 differences. Recorded scope: private counter protocol only; ownership/destruction/concurrency unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-refcount-inc-closures-20261007/final/summary.json` | `compiled` | 2 |
| `u-refcount-inc-closures-20261007/final/summary.json` | `admitted` | 2 |
| `u-refcount-inc-closures-20261007/final/summary.json` | `cases` | 1024 |
| `u-refcount-inc-closures-20261007/final/summary.json` | `differences` | 0 |
| `u-refcount-inc-closures-20261007/run.log` | `diagnostic` | {"functions": \["refcount_inc.3570", "refcount_dec_if_one"], "pilot": "refinc", "compiled": 2, "admitted": 2, "running": 2, "cases": 1024, "differences": 0, "external_source_implementations": 0, "source_scalar_fields": 3 |
| `u-refcount-inc-closures-20261007/final/audit.tsv` | `rows` | 0 |


[Key extract](u-refcount-inc-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 87 regular members; 87 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained for the historical replay/report inputs named by [closure-outcomes.json](../../../experiments/m2-busybox-set/closure-outcomes.json), [review-refcount-inc.py](../../../experiments/m2-busybox-set/review-refcount-inc.py). Those tools inspect the original member files; no new replay is being run.
