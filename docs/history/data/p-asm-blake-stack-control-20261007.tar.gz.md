# p-asm-blake-stack-control-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-blake-stack-control-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm blake stack control 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-blake-stack-control-20261007/lift.json` | `functions\[0].failure` |  |
| `p-asm-blake-stack-control-20261007/codegen.log` | `diagnostic` | error: /workspaces/repository/kernel/lib/crypto/x86/blake2s-core.S:69:0: in function blake2s_compress_ssse3 void (i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-c |
| `p-asm-blake-stack-control-20261007/codegen.log` | `diagnostic` | error: <unknown>:0:0: in function blake2s_compress_ssse3 void (i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be |


[Key extract](p-asm-blake-stack-control-20261007.tar.gz.key.csv): 795 rows, 266,090 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 8 regular members; 8 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `68349454`); 4,096 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
