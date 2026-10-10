# p-asm-attribution-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-attribution-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm attribution 20261007 experiment output.
Original experiment context: [2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md), [CENSUS.md](../../../experiments/p-asm-files/CENSUS.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-attribution-20261007/build.log` | `diagnostic` | tools/componentizer/plan/asm_module_symbols.h:50:29: error: 'triple' is a private member of 'asm_lifter::ObjectDecoder' |
| `p-asm-attribution-20261007/build.log` | `diagnostic` | tools/componentizer/plan/asm_module_symbols.h:50:44: error: 'assembly' is a private member of 'asm_lifter::ObjectDecoder' |
| `p-asm-attribution-20261007/build.log` | `diagnostic` | tools/componentizer/plan/asm_module_symbols.h:51:29: error: 'subtarget' is a private member of 'asm_lifter::ObjectDecoder' |
| `p-asm-attribution-20261007/build.log` | `diagnostic` | tools/componentizer/plan/asm_module_symbols.h:51:62: error: 'options' is a private member of 'asm_lifter::ObjectDecoder' |
| `p-asm-attribution-20261007/build.log` | `diagnostic` | tools/componentizer/plan/asm_module_symbols.h:52:61: error: 'target' is a private member of 'asm_lifter::ObjectDecoder' |
| `p-asm-attribution-20261007/build.log` | `diagnostic` | tools/componentizer/plan/asm_module_symbols.h:55:90: error: 'assembly' is a private member of 'asm_lifter::ObjectDecoder' |


[Key extract](p-asm-attribution-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 27 regular members; 25 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Table review

[Saved object/source pairs](p-asm-attribution-20261007.tar.gz.objects.csv) retains the original headerless input table, including its first data record. The [October 7 reader](https://github.com/eunomia-bpf/ebpfos/blob/22b2b2cc4/tools/componentizer/plan/asm_file_census.cpp#L83) splits each line at the tab into object path and source path. These are historical attribution inputs, not compilation or admission verdicts. The key extract records that source-defined schema.

## Retention

Raw retained as a current compiler-preparation input: [prepare-batch.py](../../../experiments/p-asm-files/prepare-batch.py) reads its `census-with-module.json` by default. The table-schema limitation is resolved; this input dependency remains.
