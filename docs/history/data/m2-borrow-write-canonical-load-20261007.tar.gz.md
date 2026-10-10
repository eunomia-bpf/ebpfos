# m2-borrow-write-canonical-load-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-borrow-write-canonical-load-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 borrow write canonical load 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This archive records the canonical stock-verifier load for the private dynptr borrowing control. The verifier processed 332 instructions with the unchanged 1,000,000 limit; that line alone does not establish execution or a differential result.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-borrow-write-canonical-load-20261007/canonical.json` | `count` | 1012 |
| `m2-borrow-write-canonical-load-20261007/stock-verifier.log` | `diagnostic` | processed 332 insns (limit 1000000) max_states_per_insn 1 total_states 25 peak_states 25 mark_read 0 |

[Key extract](m2-borrow-write-canonical-load-20261007.tar.gz.key.csv): 76 rows, 8,351 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 9 regular members; 6 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

DA removed the raw after the analysis and CSV were pushed (recorded publication `e29c0cba`); the shared inventory records 2,453,504 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.

