# v-rcu-section-pipeline-tests-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-rcu-section-pipeline-tests-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v rcu section pipeline tests 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-RCU-READ-SIDE.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-READ-SIDE.md).

Recorded invocation/tool observation (`v-rcu-section-pipeline-tests-20261007/reject-unknown.log`):

0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-contract-sections/closure_asm.so -passes=v-closure-asm,verify /workspaces/repository/results/v-rcu-section-pipeline-tests-20261007/negative.ll -o /workspaces/repository/results/v-rcu-section-pipeline-tests-20261007/negative.bc

Host atomic pipeline diagnostic: 600,000 cases and zero differences; flag/old-value aggregate and locked metadata are recorded, and two unsupported forms retained/rejected. BPF code generation completed; stock admission and KVM execution were not attempted.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-rcu-section-pipeline-tests-20261007/summary.json` | `differences` | 0 |
| `v-rcu-section-pipeline-tests-20261007/summary.json` | `host_atomic_cases` | 600000 |
| `v-rcu-section-pipeline-tests-20261007/summary.json` | `unsupported_forms_retained_and_rejected` | 2 |
| `v-rcu-section-pipeline-tests-20261007/reject-unknown.log` | `diagnostic` | CLOSURE_ASM unsupported=2 total=2 |
| `v-rcu-section-pipeline-tests-20261007/reject-unknown.log` | `diagnostic` | LLVM ERROR: unsupported closure instructions; original unsupported asm retained; no object emitted |
| `v-rcu-section-pipeline-tests-20261007/reject-unknown.log` | `diagnostic` | 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-contract-sections/closure_asm.so -passes=v-closure-asm,verify /workspaces/repository/results/v-rcu-section-pipeline-tests-20261007/negative.l |


[Key extract](v-rcu-section-pipeline-tests-20261007.tar.gz.key.csv): 91 rows, 9,330 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 24 regular members; 11 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `9aff82cf`); 16,384 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
