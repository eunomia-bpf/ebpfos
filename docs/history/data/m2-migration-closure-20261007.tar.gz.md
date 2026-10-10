# m2-migration-closure-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-migration-closure-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 migration closure 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [README.md](../../../tools/componentizer/migrate/README.md).

Recorded invocation/tool observation (`m2-migration-closure-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Private-allocation BTF migration prerequisite: 768 paired cases and zero differences. The summary explicitly records zero kernel-headline gain and zero switching proofs. The historical measurement subdirectory records 16 closed roots and 9 completed tests.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-migration-closure-20261007/summary.json` | `differences` | 0 |
| `m2-migration-closure-20261007/measurement/summary.json` | `confirmed_closure_complete` | 16 |
| `m2-migration-closure-20261007/summary.json` | `paired_cases` | 768 |
| `m2-migration-closure-20261007/summary.json` | `invalid_input_cases` | 448 |
| `m2-migration-closure-20261007/measurement/summary.json` | `load_rejected` | 805 |
| `m2-migration-closure-20261007/measurement/summary.json` | `configured_first_structural_barrier.closed_direct_graph_admitted` | 16 |

[Key extract](m2-migration-closure-20261007.tar.gz.key.csv): 2,592 rows, 312,437 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 69 regular members; 49 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 2 extraction limitations. m2-migration-closure-20261007/measurement/closures.json: 69241763 m2-migration-closure-20261007/measurement/milestone.json: 107698747 Full limitation fields are in the CSV.

