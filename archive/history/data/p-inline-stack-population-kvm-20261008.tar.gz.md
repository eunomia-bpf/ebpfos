# p-inline-stack-population-kvm-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-inline-stack-population-kvm-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p inline stack population kvm 20261008 experiment output.
Original experiment context: [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

Recorded invocation/tool observation (`p-inline-stack-population-kvm-20261008/codegen.log`):

0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/p-inline-stack-population-kvm/lifted.bc -o /workspaces/repository/.build/p-inline-stack-population-kvm/closure.o

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-inline-stack-population-kvm-20261008/codegen.log` | `diagnostic` | LLVM ERROR: Named registers not implemented for this target |
| `p-inline-stack-population-kvm-20261008/codegen.log` | `diagnostic` | 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/p-inline-stack-population-kvm/lifted.bc'. |
| `p-inline-stack-population-kvm-20261008/codegen.log` | `diagnostic` | 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@write_closure_driver' |


[Key extract](p-inline-stack-population-kvm-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 4 regular members; 4 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `657c72ed`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
