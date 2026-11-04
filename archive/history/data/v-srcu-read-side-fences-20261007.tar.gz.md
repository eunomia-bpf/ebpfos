# v-srcu-read-side-fences-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-srcu-read-side-fences-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v srcu read side fences 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-RCU-FENCES.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-FENCES.md).

Recorded invocation/tool observation (`v-srcu-read-side-fences-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

LLVM selection and section interpretation completed, but MC lowering and complete machine closure did not; two unsupported assembly sites remain. Stock admission and KVM execution were not attempted; newly admitted functions and paired cases are zero.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-srcu-read-side-fences-20261007/summary.json` | `new_admitted_functions` | 0 |
| `v-srcu-read-side-fences-20261007/summary.json` | `paired_cases` | 0 |
| `v-srcu-read-side-fences-20261007/lower-mc.log` | `diagnostic` | CLOSURE_ASM unsupported=2 total=2 |
| `v-srcu-read-side-fences-20261007/lower-mc.log` | `diagnostic` | LLVM ERROR: unsupported closure instructions; original unsupported asm retained; no object emitted |
| `v-srcu-read-side-fences-20261007/lower-mc.log` | `diagnostic` | 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-srcu-read-side-fences/closure_asm.so -passes=v-closure-asm,verify /workspaces/repository/results/v-srcu-read-side-fences-20261007/fences.bc - |
| `v-srcu-read-side-fences-20261007/source-closure.tsv` | `counts.kind.definition` | 2 |


[Key extract](v-srcu-read-side-fences-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 42 regular members; 25 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `630a0f33`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
