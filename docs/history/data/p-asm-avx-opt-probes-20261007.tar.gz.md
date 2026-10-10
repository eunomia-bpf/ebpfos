# p-asm-avx-opt-probes-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-avx-opt-probes-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm avx opt probes 20261007 experiment output.
Original experiment context: [constant-pointer-offsets.md](../../../docs/idioms/constant-pointer-offsets.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

Historical AVX probes retain stack-limit codegen errors and a native folded-pilot failure. A separate SSE log reports 1,024 paired cases, zero differences and canonical admission for private buffers; caller contexts are unmeasured. Late-log recovery also preserves two passing one-test host suites and the 10-iteration unrolling remark. This archive has no raw guest logs for that SSE summary; [its separate analysis](p-asm-blake-sse-folded-20261007.tar.gz.md) records the original control. The extract cap still limits other observations; no empty codegen log is treated as success.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-avx-opt-probes-20261007/avx-folded-pilot.log` | `diagnostic` | raise RuntimeError(f'{mode} failed; see {path}') |
| `p-asm-avx-opt-probes-20261007/avx-folded-pilot.log` | `diagnostic` | RuntimeError: native failed; see /workspaces/repository/results/p-asm-blake-avx-folded-20261007/native-kvm.log |
| `p-asm-avx-opt-probes-20261007/unrolled-codegen.log` | `diagnostic` | error: /workspaces/repository/kernel/lib/crypto/x86/blake2s-core.S:210:0: in function blake2s_compress_avx512 void (i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per |
| `p-asm-avx-opt-probes-20261007/unrolled-codegen.log` | `diagnostic` | error: <unknown>:0:0: in function blake2s_compress_avx512 void (i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can b |
| `p-asm-avx-opt-probes-20261007/recovered-codegen.log` | `diagnostic` | error: /workspaces/repository/kernel/lib/crypto/x86/blake2s-core.S:210:0: in function blake2s_compress_avx512 void (i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per |
| `p-asm-avx-opt-probes-20261007/recovered-codegen.log` | `diagnostic` | error: <unknown>:0:0: in function blake2s_compress_avx512 void (i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can b |


[Key extract](p-asm-avx-opt-probes-20261007.tar.gz.key.csv): 2,360 rows, 901,411 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 22 regular members; 13 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 1 extraction limitations. Key extract exceeded 900,000 bytes; raw retained. Full limitation fields are in the CSV.

