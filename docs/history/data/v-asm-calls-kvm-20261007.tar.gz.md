# v-asm-calls-kvm-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-asm-calls-kvm-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v asm calls kvm 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [ASSEMBLY-CALL-REVIEW.md](../../../experiments/m2-busybox-set/ASSEMBLY-CALL-REVIEW.md).

Recorded invocation/tool observation (`v-asm-calls-kvm-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Compiler-fixture control of saved_call/saved_stack_call: two compiled and admitted, 2,048 cases and zero result/state differences. Newly admitted Linux functions is zero; neither RCU read-side nor user-transfer completion follows.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-asm-calls-kvm-20261007/summary.json` | `compiled` | 2 |
| `v-asm-calls-kvm-20261007/summary.json` | `admitted` | 2 |
| `v-asm-calls-kvm-20261007/summary.json` | `cases` | 2048 |
| `v-asm-calls-kvm-20261007/summary.json` | `differences` | 0 |
| `v-asm-calls-kvm-20261007/summary.json` | `state_differences` | 0 |
| `v-asm-calls-kvm-20261007/summary.json` | `new_linux_admitted_functions` | 0 |


[Key extract](v-asm-calls-kvm-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 43 regular members; 22 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained for the historical replay/report inputs named by [compiler-fixture-diagnostics.json](../../../experiments/m2-busybox-set/compiler-fixture-diagnostics.json), [review-assembly-calls.py](../../../experiments/m2-busybox-set/review-assembly-calls.py). Those tools inspect the original member files; no new replay is being run.
