# p-inline-locked-bits-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-inline-locked-bits-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p inline locked bits 20261008 experiment output.
Original experiment context: [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

Recorded invocation/tool observation (`p-inline-locked-bits-20261008/llvm-version.txt`):

Ubuntu LLVM version 18.1.3

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-inline-locked-bits-20261008/build.log` | `diagnostic` | In file included from tools/componentizer/plan/x86_ir_pass.cpp:32: |
| `p-inline-locked-bits-20261008/build.log` | `diagnostic` | tools/componentizer/plan/mc_locked_bit_update.h:32:17: error: invalid operands to binary expression ('StringRef' and 'Twine') |
| `p-inline-locked-bits-20261008/build.log` | `diagnostic` | tools/componentizer/plan/mc_locked_bit_update.h:33:17: error: invalid operands to binary expression ('StringRef' and 'Twine') |
| `p-inline-locked-bits-20261008/build.log` | `diagnostic` | tools/componentizer/plan/mc_locked_bit_update.h:34:17: error: invalid operands to binary expression ('StringRef' and 'Twine') |
| `p-inline-locked-bits-20261008/controls.log` | `diagnostic` | FAIL: test_locked_bit_updates_use_the_atomic_old_word (__main__.InlineConstraints.test_locked_bit_updates_use_the_atomic_old_word) |
| `p-inline-locked-bits-20261008/controls.log` | `diagnostic` | FAILED (failures=1) |


[Key extract](p-inline-locked-bits-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 26 regular members; 22 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `1122a547`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
