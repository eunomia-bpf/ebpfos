# p-asm-blake-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-blake-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm blake 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [constant-loop-counts.md](../../../docs/idioms/constant-loop-counts.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The saved numeric review records 1,024 cases and zero differences for native assembly in KVM; it explicitly is not BPF execution. BPF lifting/codegen and load observations are separate CSV fields, not a source admission inferred from those native cases.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-blake-20261007/native-numeric-review.json` | `cases` | 1024 |
| `p-asm-blake-20261007/native-numeric-review.json` | `differences` | 0 |
| `p-asm-blake-20261007/native-lift-diagnostic.json` | `differences` | 0 |
| `p-asm-blake-20261007/lift.json` | `functions\[0].failure` |  |
| `p-asm-blake-20261007/bpf-verifier.log` | `diagnostic` | invalid access to map value, value_size=160 off=162 size=1 |
| `p-asm-blake-20261007/bpf-verifier.log` | `diagnostic` | processed 8027 insns (limit 1000000) max_states_per_insn 4 total_states 35 peak_states 35 mark_read 0 |


[Key extract](p-asm-blake-20261007.tar.gz.key.csv): 2,060 rows, 246,113 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 32 regular members; 29 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `68349454`); 2,633,728 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
