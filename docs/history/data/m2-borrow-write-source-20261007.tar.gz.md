# m2-borrow-write-source-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-borrow-write-source-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 borrow write source 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

Recorded invocation/tool observation (`m2-borrow-write-source-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The private pointer-borrowing control covers `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`, `__bpf_dynptr_is_rdonly` and `bpf_dynptr_set_null`: 4 compiled/admitted functions, 1,024 cases, zero recorded differences. Ownership, publication and destruction remain unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-borrow-write-source-20261007/summary.json` | `compiled` | 4 |
| `m2-borrow-write-source-20261007/summary.json` | `admitted` | 4 |
| `m2-borrow-write-source-20261007/summary.json` | `cases` | 1024 |
| `m2-borrow-write-source-20261007/summary.json` | `differences` | 0 |
| `m2-borrow-write-source-20261007/producer-summary.json` | `compiled` | 4 |
| `m2-borrow-write-source-20261007/producer-summary.json` | `admitted` | 4 |

[Key extract](m2-borrow-write-source-20261007.tar.gz.key.csv): 466 rows, 46,524 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 30 regular members; 22 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

DA removed the raw after the analysis and CSV were pushed (recorded publication `e29c0cba`); the shared inventory records 16,158,720 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.

