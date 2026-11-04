# v-hardware-fences-readonly-unit-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-hardware-fences-readonly-unit-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v hardware fences readonly unit 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-RCU-FENCES.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-FENCES.md).

Recorded invocation/tool observation (`v-hardware-fences-readonly-unit-20261007/plain-fence-rejection.log`):

0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-hardware-fences-readonly-unit-20261007/fences.bc -o /workspaces/repository/results/v-hardware-fences-readonly-unit-20261007/unsupported.o

Host-only fence control: 200,000 paired cases, zero differences, eleven unsupported assembly forms and four weaker/single-thread fences retained. BPF code generation succeeded, but stock admission and KVM execution are explicitly false.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-hardware-fences-readonly-unit-20261007/summary.json` | `differences` | 0 |
| `v-hardware-fences-readonly-unit-20261007/summary.json` | `host_paired_cases` | 200000 |
| `v-hardware-fences-readonly-unit-20261007/plain-fence-rejection.log` | `diagnostic` | LLVM ERROR: Cannot select: 0x5b160342b310: ch = AtomicFence 0x5b160342b1c0, TargetConstant:i64<7>, TargetConstant:i64<1> |
| `v-hardware-fences-readonly-unit-20261007/plain-fence-rejection.log` | `diagnostic` | 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/v-hardware-fences-readonly-unit-20261007/fences.bc -o /workspaces/repository/results/v-hardware-fences-readonly-unit-2026100 |
| `v-hardware-fences-readonly-unit-20261007/plain-fence-rejection.log` | `diagnostic` | 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/v-hardware-fences-readonly-unit-20261007/fences.bc'. |
| `v-hardware-fences-readonly-unit-20261007/plain-fence-rejection.log` | `diagnostic` | 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@lift_stack' |


[Key extract](v-hardware-fences-readonly-unit-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 32 regular members; 15 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `7fbc1e53`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
