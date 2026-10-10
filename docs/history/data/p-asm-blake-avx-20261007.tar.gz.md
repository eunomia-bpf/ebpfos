# p-asm-blake-avx-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-blake-avx-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm blake avx 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The native-lift numeric review records 1,024 cases and zero differences for LLVM-native IR in KVM, explicitly not eBPF or same-function native differential evidence. BPF codegen separately reports stack-limit errors; the numeric check proves no stock BPF admission.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-blake-avx-20261007/native-lift-numeric-review.json` | `cases` | 1024 |
| `p-asm-blake-avx-20261007/native-lift-numeric-review.json` | `differences` | 0 |
| `p-asm-blake-avx-20261007/lift.json` | `functions\[0].failure` |  |
| `p-asm-blake-avx-20261007/codegen.log` | `diagnostic` | error: /workspaces/repository/kernel/lib/crypto/x86/blake2s-core.S:210:0: in function blake2s_compress_avx512 void (i64, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per |
| `p-asm-blake-avx-20261007/canonical-lift.json` | `functions\[0].failure` |  |
| `p-asm-blake-avx-20261007/closure-measurement.json` | `before.closed_direct_graph_admitted` | 79 |


[Key extract](p-asm-blake-avx-20261007.tar.gz.key.csv): 2,243 rows, 288,591 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 32 regular members; 30 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `68349454`); 1,478,656 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
