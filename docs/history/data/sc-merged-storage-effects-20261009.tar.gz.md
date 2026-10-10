# sc-merged-storage-effects-20261009.tar.gz

Reviewed 2026-10-10 from `results/sc-merged-storage-effects-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained sc merged storage effects 20261009 experiment output.

Recorded invocation/tool observation (`sc-merged-storage-effects-20261009/static_calls-tests/__SCK__open-rejection.log`):

0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-immutable-call-effects-20261009/guarded.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-immutable-call-effects-20261009/static_calls-tests/lowered.bc -disable-output

Static effect/priority audit records 36 lowered and 3,514 unresolved indirect calls, 374 bindings, zero newly closed target sets and zero newly admitted functions. Its priority table uses 21,462 image roots and 2,142 frozen core roots; known-path memberships may overcount mixed open/closed sites and do not establish admission.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-merged-storage-effects-20261009/summary.json` | `functions_newly_admitted` | 0 |
| `sc-merged-storage-effects-20261009/summary.json` | `initial_control_failures` | Initial test reused a globally erased native data field, then used a store as its own dominating declaration. Corrected control storage and declaration point; logs retained. Product refusals preserved. |
| `sc-merged-storage-effects-20261009/priority/summary.json` | `top\[0].site_count` | 28 |
| `sc-merged-storage-effects-20261009/priority/summary.json` | `top\[0].caller_count` | 24 |
| `sc-merged-storage-effects-20261009/priority/summary.json` | `top\[0].target_count` | 5 |
| `sc-merged-storage-effects-20261009/priority/summary.json` | `top\[1].site_count` | 1 |


[Key extract](sc-merged-storage-effects-20261009.tar.gz.key.csv): 7,066 rows, 900,352 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 800 regular members; 174 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. sc-merged-storage-effects-20261009/before-discovery.json: 118432468 sc-merged-storage-effects-20261009/guarded-discovery.json: 119023316 Key extract exceeded 900,000 bytes; raw retained. Full limitation fields are in the CSV.

