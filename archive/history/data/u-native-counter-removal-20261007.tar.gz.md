# u-native-counter-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-native-counter-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u native counter removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`results/u-native-counter-removal-20261007/after/compiler.txt`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Removal audit: six source bodies admitted before and after, 573 analyzed instructions, zero gain and explicitly no execution this run. Repeated workstream totals are historical, not new admission.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-native-counter-removal-20261007/summary.json` | `before_admitted` | 6 |
| `results/u-native-counter-removal-20261007/summary.json` | `after_admitted` | 6 |
| `results/u-native-counter-removal-20261007/summary.json` | `u_distinct_compiled` | 20 |
| `results/u-native-counter-removal-20261007/summary.json` | `u_distinct_admitted` | 20 |
| `results/u-native-counter-removal-20261007/host-runtime.log` | `diagnostic` | COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6 |
| `results/u-native-counter-removal-20261007/after/console.log` | `diagnostic` | ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52) |


[Key extract](u-native-counter-removal-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 20 regular members; 16 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
