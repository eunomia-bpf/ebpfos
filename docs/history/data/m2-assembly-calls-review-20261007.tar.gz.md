# m2-assembly-calls-review-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-assembly-calls-review-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 assembly calls review 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [ASSEMBLY-CALL-REVIEW.md](../../../experiments/m2-busybox-set/ASSEMBLY-CALL-REVIEW.md).

Recorded invocation/tool observation (`m2-assembly-calls-review-20261007/fixture/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-assembly-calls-review-20261007/fixture/summary.json` | `compiled` | 2 |
| `m2-assembly-calls-review-20261007/fixture/summary.json` | `admitted` | 2 |
| `m2-assembly-calls-review-20261007/fixture/summary.json` | `cases` | 2048 |
| `m2-assembly-calls-review-20261007/fixture/summary.json` | `differences` | 0 |
| `m2-assembly-calls-review-20261007/fixture/summary.json` | `state_differences` | 0 |
| `m2-assembly-calls-review-20261007/fixture/summary.json` | `new_linux_admitted_functions` | 0 |

[Key extract](m2-assembly-calls-review-20261007.tar.gz.key.csv): 1,681 rows, 282,994 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 225 regular members; 67 selected text observations. Images, IR/BTF and objects were not copied. Logs up to 2 MB were inspected; larger text remains unreviewed. Line coordinates refer to the inspected text after ANSI removal and CR-to-newline normalization, not raw byte positions.

## Retention

Raw removed on 2026-10-10 after analysis and CSV were pushed in `64cb1c85`; 3,710,976 allocated bytes released. Key observations remain in the committed CSV; this record does not reconstruct omitted binaries or traces.

