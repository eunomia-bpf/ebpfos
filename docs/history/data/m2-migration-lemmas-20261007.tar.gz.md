# m2-migration-lemmas-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-migration-lemmas-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 migration lemmas 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [migration-values.md](../../../docs/idioms/migration-values.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Z3 5.1.0 records 39 unsatisfiable conditional byte/frame and integer lemmas, plus 5 satisfiable counterexample controls. Manual emitter correspondence is neither translation validation nor a generator/switching proof. New KVM runs and source admission gain are both zero.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-migration-lemmas-20261007/summary.json` | `sat_counterexample_controls` | 5 |
| `m2-migration-lemmas-20261007/summary.json` | `unsat_lemmas` | 39 |
| `m2-migration-lemmas-20261007/summary.json` | `z3_version` | 5.1.0 |
| `m2-migration-lemmas-20261007/summary.json` | `new_kvm_runs` | 0 |
| `m2-migration-lemmas-20261007/summary.json` | `source_admission_gain` | 0 |

[Key extract](m2-migration-lemmas-20261007.tar.gz.key.csv): 334 rows, 31,053 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 58 regular members; 12 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `2323b85c`); 24,576 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
