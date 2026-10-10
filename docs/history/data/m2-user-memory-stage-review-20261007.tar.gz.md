# m2-user-memory-stage-review-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-user-memory-stage-review-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 user memory stage review 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [USER-MEMORY-COMPILATION.md](../../../experiments/m2-busybox-set/USER-MEMORY-COMPILATION.md).

Recorded invocation/tool observation (`m2-user-memory-stage-review-20261007/producer/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original RCU/user-memory candidates completed LLVM selection and section interpretation but not MC lowering or machine closure: 7/11 unsupported assembly sites remain. Stock admission and KVM were not attempted; new admissions and paired cases are zero. The 72 closed-root count belongs to an older join.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-user-memory-stage-review-20261007/summary.json` | `confirmed_closure_complete` | 72 |
| `m2-user-memory-stage-review-20261007/summary.json` | `load_rejected` | 805 |
| `m2-user-memory-stage-review-20261007/summary.json` | `configured_first_structural_barrier.closed_direct_graph_admitted` | 72 |
| `m2-user-memory-stage-review-20261007/summary.json` | `rejected_fixture_contexts` | 18 |
| `m2-user-memory-stage-review-20261007/producer/summary.json` | `new_admitted_functions` | 0 |
| `m2-user-memory-stage-review-20261007/producer/summary.json` | `paired_cases` | 0 |


[Key extract](m2-user-memory-stage-review-20261007.tar.gz.key.csv): 6,163 rows, 852,609 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 168 regular members; 116 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 2 extraction limitations. m2-user-memory-stage-review-20261007/census.json: 135814219 m2-user-memory-stage-review-20261007/closures.json: 69133398 Full limitation fields are in the CSV.

