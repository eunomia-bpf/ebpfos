# m2-fifo-record-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-fifo-record-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 fifo record round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [FIFO-RECORD-REVIEW.md](../../../experiments/m2-busybox-set/FIFO-RECORD-REVIEW.md).

Recorded invocation/tool observation (`m2-fifo-record-round-20261007/design.md`):

can use a different algorithm, a different Linux version or a different

The original private-buffer record FIFO control compiled/admitted 7 functions and compared 1,024 cases with zero differences. The tight FIFO control compiled/admitted 4 with 1,024 cases and zero differences. Host-only trials remain separately labelled; allocation, ownership transfer and concurrency are unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-fifo-record-round-20261007/summary.json` | `confirmed_closure_complete` | 98 |
| `m2-fifo-record-round-20261007/tight/u-kfifo-tight-20261007/final-32/summary.json` | `compiled` | 4 |
| `m2-fifo-record-round-20261007/tight/u-kfifo-tight-20261007/final-32/summary.json` | `admitted` | 4 |
| `m2-fifo-record-round-20261007/tight/u-kfifo-tight-20261007/final-32/summary.json` | `cases` | 1024 |
| `m2-fifo-record-round-20261007/tight/u-kfifo-tight-20261007/final-32/summary.json` | `differences` | 0 |
| `m2-fifo-record-round-20261007/tight/u-kfifo-tight-20261007/finite-32/summary.json` | `compiled` | 4 |

[Key extract](m2-fifo-record-round-20261007.tar.gz.key.csv): 6,990 rows, 900,636 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 957 regular members; 436 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 6 extraction limitations. m2-fifo-record-round-20261007/census.json: 135814219 m2-fifo-record-round-20261007/closures.json: 189026406 m2-fifo-record-round-20261007/compiled-census.json: 144695776 Full limitation fields are in the CSV.

