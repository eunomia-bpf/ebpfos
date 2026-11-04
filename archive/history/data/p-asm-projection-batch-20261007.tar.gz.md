# p-asm-projection-batch-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-projection-batch-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm projection batch 20261007 experiment output.
Original experiment context: [2026-10-08-assembly-batch-before-short-report.md](../../../docs/history/2026-10-08-assembly-batch-before-short-report.md).

Recorded invocation/tool observation (`p-asm-projection-batch-20261007/commands.txt`):

clang++-18 -O2 /workspaces/repository/tools/componentizer/plan/asm_file_batch.cpp -I/usr/lib/llvm-18/include -std=c++17 -fno-exceptions -funwind-tables -D_GNU_SOURCE -D__STDC_CONSTANT_MACROS -D__STDC_FORMAT_MACROS -D__STDC_LIMIT_MACROS -L/usr/lib/llvm-18/lib -lLLVM-18 -o /workspaces/repository/.build/p-asm-batch/batch

The direction-host summary explicitly records no stock admission attempt, no KVM execution attempt and zero newly admitted Linux functions. Projection/lifting diagnostics remain separate from admission.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-projection-batch-20261007/direction-host/summary.json` | `compiler_controls.c-entry.failure` |  |
| `p-asm-projection-batch-20261007/direction-host/summary.json` | `compiler_controls.empty-clobber.failure` |  |
| `p-asm-projection-batch-20261007/direction-host/summary.json` | `compiler_controls.set.failure` | C ABI call or return requires a clear direction flag |
| `p-asm-projection-batch-20261007/direction-host/summary.json` | `compiler_controls.set-clear.failure` |  |
| `p-asm-projection-batch-20261007/direction-host/summary.json` | `compiler_controls.pop-flags.failure` | C ABI call or return requires a clear direction flag |
| `p-asm-projection-batch-20261007/direction-host/summary.json` | `compiler_controls.unknown-clear.failure` |  |


[Key extract](p-asm-projection-batch-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 296 regular members; 170 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `b7005300`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
