# m2-masked-blake-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-masked-blake-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 masked blake round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [MASKED-BLAKE-CLOSURES.md](../../../experiments/m2-busybox-set/MASKED-BLAKE-CLOSURES.md).

Recorded invocation/tool observation (`m2-masked-blake-round-20261007/masked/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The private masked/aliased-input control covers 3 ALPS functions: 3 admitted, 1,024 cases, zero differences. The private Blake2s control separately records 1,024 paired cases and zero differences. Shared authority/synchronization and original Blake2s caller contexts remain unmeasured.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-masked-blake-round-20261007/summary.json` | `confirmed_closure_complete` | 83 |
| `m2-masked-blake-round-20261007/blake/summary.json` | `differences` | 0 |
| `m2-masked-blake-round-20261007/masked/summary.json` | `compiled` | 3 |
| `m2-masked-blake-round-20261007/masked/summary.json` | `admitted` | 3 |
| `m2-masked-blake-round-20261007/masked/summary.json` | `cases` | 1024 |
| `m2-masked-blake-round-20261007/masked/summary.json` | `differences` | 0 |

[Key extract](m2-masked-blake-round-20261007.tar.gz.key.csv): 6,476 rows, 901,886 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 349 regular members; 216 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 8 extraction limitations. m2-masked-blake-round-20261007/census.json: 135814219 Key extract exceeded 900,000 bytes; raw retained. m2-masked-blake-round-20261007/closures.json: 186412525 Full limitation fields are in the CSV.

