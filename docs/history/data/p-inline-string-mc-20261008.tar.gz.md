# p-inline-string-mc-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-inline-string-mc-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p inline string mc 20261008 experiment output.
Original experiment context: [2026-10-08-assembly-batch-before-short-report.md](../../../docs/history/2026-10-08-assembly-batch-before-short-report.md), [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The original diagnostic summary records gain three. It belongs to that historical comparison; this review neither reruns WK nor adds current admission credit.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-inline-string-mc-20261008/build.log` | `diagnostic` | tools/componentizer/plan/x86_ir_pass.cpp:92:39: error: expected ';' after expression |
| `p-inline-string-mc-20261008/build.log` | `diagnostic` | tools/componentizer/plan/x86_ir_pass.cpp:92:19: error: no member named 'SourceDirectionFlags' in namespace 'asm_lifter' |
| `p-inline-string-mc-20261008/build.log` | `diagnostic` | tools/componentizer/plan/x86_ir_pass.cpp:93:11: error: use of undeclared identifier 'machineFeatures' |
| `p-inline-string-mc-20261008/build.log` | `diagnostic` | tools/componentizer/plan/x86_ir_pass.cpp:93:29: error: use of undeclared identifier 'machineFeatures' |
| `p-inline-string-mc-20261008/build.log` | `diagnostic` | tools/componentizer/plan/x86_ir_pass.cpp:96:38: error: use of undeclared identifier 'directions' |
| `p-inline-string-mc-20261008/build.log` | `diagnostic` | tools/componentizer/plan/x86_ir_pass.cpp:1307:36: error: use of undeclared identifier 'clearDirectionSites' |


[Key extract](p-inline-string-mc-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 62 regular members; 37 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `8dec38bc`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
