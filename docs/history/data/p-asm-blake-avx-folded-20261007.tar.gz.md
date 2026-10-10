# p-asm-blake-avx-folded-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-blake-avx-folded-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm blake avx folded 20261007 experiment output.
Original experiment context: [2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The folded AVX numeric review records 1,024 cases and zero differences for LLVM-native IR in KVM, explicitly not eBPF or same-function native differential evidence. Native review and BPF codegen/load observations remain separate; numeric agreement alone establishes no stock admission.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-blake-avx-folded-20261007/native-lift-numeric-review.json` | `cases` | 1024 |
| `p-asm-blake-avx-folded-20261007/native-lift-numeric-review.json` | `differences` | 0 |
| `p-asm-blake-avx-folded-20261007/lift.json` | `functions\[0].failure` |  |
| `p-asm-blake-avx-folded-20261007/bpf-control.json` | `bpf_execution_cases` | 1024 |
| `p-asm-blake-avx-folded-20261007/bpf-control.json` | `numeric_review_differences` | 0 |
| `p-asm-blake-avx-folded-20261007/bpf-control.json` | `native_failure` | native failed; see /workspaces/repository/results/p-asm-blake-avx-folded-20261007/native-kvm.log |


[Key extract](p-asm-blake-avx-folded-20261007.tar.gz.key.csv): 2,397 rows, 310,815 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 47 regular members; 41 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `68349454`); 2,482,176 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
