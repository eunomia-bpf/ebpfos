# u-removal-reports-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-removal-reports-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u removal reports 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`results/u-removal-reports-20261007/function-units/commands.log`):

COMMAND clang -O1 -g -emit-llvm -c /tmp/function-units-5fubnthm/source.c -o /tmp/function-units-5fubnthm/source.bc

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-removal-reports-20261007/import-debug.log` | `diagnostic` | LK_IMPORT_DEBUG_HOST_PASS module and cached-unit unresolved symbols stay ordinary; linked compiled providers preserve defined FUNC BTF and scalar prototype; objects open; KVM unmeasured |
| `results/u-removal-reports-20261007/function-units.log` | `diagnostic` | FUNCTION_UNITS_HOST_PASS alias canonicalization, one body/unit, full closure, three compiled calls, BPF codegen; 201 inputs per form; KVM unmeasured |
| `results/u-removal-reports-20261007/import-debug/units-calls.tsv` | `counts.kind.import_boundary` | 1 |
| `results/u-removal-reports-20261007/import-debug/units-calls.tsv` | `rows` | 1 |
| `results/u-removal-reports-20261007/import-debug/module-calls.tsv` | `counts.kind.import_boundary` | 1 |
| `results/u-removal-reports-20261007/import-debug/module-calls.tsv` | `rows` | 1 |


[Key extract](u-removal-reports-20261007.tar.gz.key.csv): 157 rows, 25,036 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 14 regular members; 12 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `9aff82cf`); 4,096 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
