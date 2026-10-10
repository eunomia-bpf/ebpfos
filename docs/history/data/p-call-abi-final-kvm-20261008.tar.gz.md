# p-call-abi-final-kvm-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-call-abi-final-kvm-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p call abi final kvm 20261008 experiment output.
Original experiment context: [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-call-abi-final-kvm-20261008/bpf-verifier.log` | `diagnostic` | Caller passes invalid args into func#4 ('call_scalar_pointer') |
| `p-call-abi-final-kvm-20261008/bpf-verifier.log` | `diagnostic` | processed 49 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0 |
| `p-call-abi-final-kvm-20261008/bpf-execution.log` | `diagnostic` | libbpf: prog 'write_closure_driver': BPF program load failed: -EINVAL |
| `p-call-abi-final-kvm-20261008/bpf-execution.log` | `diagnostic` | libbpf: prog 'write_closure_driver': failed to load: -EINVAL |
| `p-call-abi-final-kvm-20261008/bpf-execution.log` | `diagnostic` | libbpf: failed to load object '/closure.o' |
| `p-call-abi-final-kvm-20261008/assembly-report.json` | `functions\[0].abi_failure` |  |


[Key extract](p-call-abi-final-kvm-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 17 regular members; 14 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `b7005300`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
