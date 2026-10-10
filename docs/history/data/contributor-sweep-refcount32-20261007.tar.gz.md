# contributor-sweep-refcount32-20261007.tar.gz

Reviewed 2026-10-10 from `results/omp-sweep-refcount32-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained contributor sweep refcount32 20261007 experiment output.
Original experiment context: [2026-10-10-contributor-differential-rounds.md](../../../docs/history/2026-10-10-omp-differential-rounds.md), [STATUS.md](../../../experiments/omp-differential/STATUS.md).

Recorded invocation/tool observation (`omp-sweep-refcount32-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `refcount_dec_if_one`, `refcount_warn_saturate`. Its summary records 2 compiled, 2 admitted, 1024 cases, 0 differences. Recorded scope: private counter protocol only; ownership/destruction/concurrency unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `omp-sweep-refcount32-20261007/summary.json` | `compiled` | 2 |
| `omp-sweep-refcount32-20261007/summary.json` | `admitted` | 2 |
| `omp-sweep-refcount32-20261007/summary.json` | `cases` | 1024 |
| `omp-sweep-refcount32-20261007/summary.json` | `differences` | 0 |
| `omp-sweep-refcount32-20261007/audit.tsv` | `rows` | 0 |
| `omp-sweep-refcount32-20261007/writes.tsv` | `numeric_float_summary.bytes.count` | 2 |


[Key extract](omp-sweep-refcount32-20261007.tar.gz.key.csv): 459 rows, 43,167 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 41 regular members; 41 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `68349454`); 24,576 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
