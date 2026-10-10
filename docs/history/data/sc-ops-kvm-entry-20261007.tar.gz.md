# sc-ops-kvm-entry-20261007.tar.gz

Reviewed 2026-10-10 from `results/sc-ops-kvm-entry-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained sc ops kvm entry 20261007 experiment output.

Recorded invocation/tool observation (`sc-ops-kvm-entry-20261007/llc-version.log`):

Ubuntu LLVM version 18.1.3

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-ops-kvm-entry-20261007/bpf-kvm.log` | `diagnostic` | libbpf: prog 'ops_driver': BPF program load failed: -EINVAL |
| `sc-ops-kvm-entry-20261007/bpf-kvm.log` | `diagnostic` | libbpf: prog 'ops_driver': failed to load: -EINVAL |
| `sc-ops-kvm-entry-20261007/bpf-kvm.log` | `diagnostic` | libbpf: failed to load object '/closure.o' |
| `sc-ops-kvm-entry-20261007/bpf-verifier.log` | `diagnostic` | Caller passes invalid args into func#1 ('get_operations') |
| `sc-ops-kvm-entry-20261007/bpf-verifier.log` | `diagnostic` | processed 4 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0 |


[Key extract](sc-ops-kvm-entry-20261007.tar.gz.key.csv): 233 rows, 19,892 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 53 regular members; 21 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `4d1587c8`); 11,505,664 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
