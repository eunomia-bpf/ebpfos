# p-asm-string-mc-all-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-asm-string-mc-all-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p asm string mc all 20261008 experiment output.
Original experiment context: [2026-10-08-assembly-batch-before-short-report.md](../../../docs/history/2026-10-08-assembly-batch-before-short-report.md), [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

Recorded invocation/tool observation (`p-asm-string-mc-all-20261008/commands.txt`):

clang++-18 -O2 /workspaces/repository/tools/componentizer/plan/asm_file_batch.cpp -I/usr/lib/llvm-18/include -std=c++17 -fno-exceptions -funwind-tables -D_GNU_SOURCE -D__STDC_CONSTANT_MACROS -D__STDC_FORMAT_MACROS -D__STDC_LIMIT_MACROS -L/usr/lib/llvm-18/lib -lLLVM-18 -o /workspaces/repository/.build/p-asm-string-mc/batch

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-string-mc-all-20261008/batch.log` | `diagnostic` | batch: /usr/lib/llvm-18/include/llvm/Support/Casting.h:662: decltype(auto) llvm::dyn_cast(From *) \[To = llvm::CallInst, From = llvm::Value]: Assertion `detail::isPresent(Val) && "dyn_cast on a non-existent value"' faile |


[Key extract](p-asm-string-mc-all-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 6 regular members; 6 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
