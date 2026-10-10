# v-user-memory-clamp-closure-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-user-memory-clamp-closure-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v user memory clamp closure 20261007 experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [USER-MEMORY-COMPILATION.md](../../../experiments/m2-busybox-set/USER-MEMORY-COMPILATION.md).

Recorded invocation/tool observation (`v-user-memory-clamp-closure-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

LLVM selection completed, but MC lowering and complete machine closure did not. Stock admission and KVM execution were not attempted; newly admitted functions and paired cases are zero. The failed source selection does not establish executable user-memory transfers.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-user-memory-clamp-closure-20261007/summary.json` | `new_admitted_functions` | 0 |
| `v-user-memory-clamp-closure-20261007/summary.json` | `paired_cases` | 0 |
| `v-user-memory-clamp-closure-20261007/lower-mc.log` | `diagnostic` | CLOSURE_ASM unsupported=11 total=11 |
| `v-user-memory-clamp-closure-20261007/lower-mc.log` | `diagnostic` | LLVM ERROR: unsupported closure instructions; original unsupported asm retained; no object emitted |
| `v-user-memory-clamp-closure-20261007/lower-mc.log` | `diagnostic` | 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-contract-sections/closure_asm.so -passes=v-closure-asm,verify /workspaces/repository/results/v-user-memory-clamp-closure-20261007/clamped.bc  |
| `v-user-memory-clamp-closure-20261007/source-closure.tsv` | `counts.kind.definition` | 2 |


[Key extract](v-user-memory-clamp-closure-20261007.tar.gz.key.csv): 488 rows, 52,892 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 53 regular members; 31 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `9aff82cf`); 53,268,480 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
