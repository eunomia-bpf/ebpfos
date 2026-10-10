# m2-remove-migration-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-remove-migration-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 remove migration 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [README.md](../../../tools/componentizer/migrate/README.md).

Recorded invocation/tool observation (`m2-remove-migration-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Private BTF declared-removal/current-state/recreated-default prerequisite: 768 paired cases, 40 post-state words and zero differences; 160 successful projections and 224 invalid inputs. The summary records zero kernel-headline gain and zero switching proofs.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-remove-migration-20261007/summary.json` | `differences` | 0 |
| `m2-remove-migration-20261007/summary.json` | `paired_cases` | 768 |
| `m2-remove-migration-20261007/summary.json` | `invalid_input_cases` | 224 |
| `m2-remove-migration-20261007/accounting-tests.log` | `diagnostic` | ERROR: setUpClass (test_closure_bodies.Bodies) |
| `m2-remove-migration-20261007/accounting-tests.log` | `diagnostic` | return run(*popenargs, stdout=PIPE, timeout=timeout, check=True, |
| `m2-remove-migration-20261007/accounting-tests.log` | `diagnostic` | FAILED (errors=1) |


[Key extract](m2-remove-migration-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 70 regular members; 43 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3f21b98a`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
