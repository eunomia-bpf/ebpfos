# m2-kfifo-round-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-kfifo-round-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 kfifo round 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [KFIFO-REVIEW.md](../../../experiments/m2-busybox-set/KFIFO-REVIEW.md).

Recorded invocation/tool observation (`m2-kfifo-round-20261007/first-replay-lift.log`):

0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/m2-kfifo-review/x86.so -passes=p-x86-lower,verify /workspaces/repository/.build/m2-kfifo-review/sections.bc -o /workspaces/repository/.build/m2-kfifo-review/lifted.bc

The original source control covers `__kfifo_init`, `__kfifo_in`, `__kfifo_out`, `__kfifo_out_peek`: 4 compiled, 4 admitted, 1024 cases and 0 recorded differences. Recorded scope: private caller-owned buffer constructed and consumed by source exports; allocation/ownership transfer/concurrency unproved.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-kfifo-round-20261007/summary.json` | `confirmed_closure_complete` | 91 |
| `m2-kfifo-round-20261007/u-kfifo-source-closures-20261007/summary.json` | `compiled` | 4 |
| `m2-kfifo-round-20261007/u-kfifo-source-closures-20261007/summary.json` | `admitted` | 4 |
| `m2-kfifo-round-20261007/u-kfifo-source-closures-20261007/summary.json` | `cases` | 1024 |
| `m2-kfifo-round-20261007/u-kfifo-source-closures-20261007/summary.json` | `differences` | 0 |
| `m2-kfifo-round-20261007/u-kfifo-source-closures-20261007/first-success/summary.json` | `compiled` | 4 |

[Key extract](m2-kfifo-round-20261007.tar.gz.key.csv): 7,436 rows, 901,464 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 699 regular members; 439 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 6 extraction limitations. m2-kfifo-round-20261007/census.json: 135814219 m2-kfifo-round-20261007/closures.json: 189027619 m2-kfifo-round-20261007/compiled-census.json: 144695776 Full limitation fields are in the CSV.

