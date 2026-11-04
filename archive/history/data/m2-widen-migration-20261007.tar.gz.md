# m2-widen-migration-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-widen-migration-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 widen migration 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [README.md](../../../tools/componentizer/migrate/README.md).

Recorded invocation/tool observation (`m2-widen-migration-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Private BTF widening/current-state/partial-reverse prerequisite: 768 paired cases, zero differences, 80 successful projections and 304 invalid inputs. Eighty nonrepresentable current values produce no target writes. Kernel-headline gain and switching proofs are zero.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-widen-migration-20261007/summary.json` | `differences` | 0 |
| `m2-widen-migration-20261007/summary.json` | `paired_cases` | 768 |
| `m2-widen-migration-20261007/summary.json` | `invalid_input_cases` | 304 |
| `m2-widen-migration-20261007/summary.json` | `invalid_extent_null_overlap_cases` | 224 |
| `m2-widen-migration-20261007/summary.json` | `nonrepresentable_current_value_cases_without_target_writes` | 80 |
| `m2-widen-migration-20261007/payload-sha256.json` | `generator-controls-initial-failure.log` | 79d770f8f07a642bd018eb7148a63fc5befe9030211436b2ac4576cdffc7efe4 |


[Key extract](m2-widen-migration-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 68 regular members; 41 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3f21b98a`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
