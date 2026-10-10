# m2-pointer-observations-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-pointer-observations-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 pointer observations 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md), [POINTER-OBSERVATIONS.md](../../../experiments/m2-busybox-set/POINTER-OBSERVATIONS.md).

Recorded invocation/tool observation (`m2-pointer-observations-20261007/clang-version.txt`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Historical static pointer-operation analysis of 20,965 IR definitions: 10,821 functions have records (710 traced), and 5,858 have non-null records (437 traced). The function collection is an input inventory; these observations are not admission or a runtime authority proof.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-pointer-observations-20261007/census.json` | `site_counts.encoded_arithmetic` | 9639 |
| `m2-pointer-observations-20261007/census.json` | `site_counts.encoded_assembly_argument` | 190 |
| `m2-pointer-observations-20261007/census.json` | `site_counts.encoded_call_argument` | 953 |
| `m2-pointer-observations-20261007/census.json` | `site_counts.encoded_comparison` | 2458 |
| `m2-pointer-observations-20261007/census.json` | `site_counts.encoded_control` | 180 |
| `m2-pointer-observations-20261007/census.json` | `site_counts.encoded_reconstruction` | 3450 |


[Key extract](m2-pointer-observations-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 31 regular members; 26 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `1122a547`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
