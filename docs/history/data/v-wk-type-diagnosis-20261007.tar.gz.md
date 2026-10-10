# v-wk-type-diagnosis-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-wk-type-diagnosis-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v wk type diagnosis 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md).

Recorded invocation/tool observation (`v-wk-type-diagnosis-20261007/host-controls/commands.log.gz`):

COMMAND clang -O1 -g -emit-llvm -c /workspaces/repository/.build/v-wk-type-diagnosis-20261007/host-controls/source.c -o /workspaces/repository/.build/v-wk-type-diagnosis-20261007/host-controls/source.bc

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-wk-type-diagnosis-20261007/emitted-rows/0.json.gz` | `compiled` | True |
| `v-wk-type-diagnosis-20261007/emitted-rows/0.json.gz` | `admitted` | False |
| `v-wk-type-diagnosis-20261007/emitted-rows/1.json.gz` | `compiled` | True |
| `v-wk-type-diagnosis-20261007/emitted-rows/1.json.gz` | `admitted` | False |
| `v-wk-type-diagnosis-20261007/emitted-rows/2.json.gz` | `compiled` | True |
| `v-wk-type-diagnosis-20261007/emitted-rows/2.json.gz` | `admitted` | False |


[Key extract](v-wk-type-diagnosis-20261007.tar.gz.key.csv): 5,722 rows, 900,406 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 42,042 regular members; 9,297 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 3 extraction limitations. Key extract exceeded 900,000 bytes; raw retained. v-wk-type-diagnosis-20261007/emitted-per-function.jsonl.gz: decompressed text exceeds 2000000 bytes v-wk-type-diagnosis-20261007/visibility-batch/emitted-per-function.jsonl.gz: decompressed text exceeds 2000000 bytes Full limitation fields are in the CSV.

