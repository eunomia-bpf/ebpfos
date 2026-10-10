# v-dynptr-full-access-20261007-control.tar.gz

Reviewed 2026-10-10 from `results/v-dynptr-full-access-20261007-control.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v dynptr full access 20261007 control experiment output.
Original experiment context: [2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md), [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [DYNPTR-ACCESS.md](../../../experiments/m2-busybox-set/DYNPTR-ACCESS.md).

Recorded invocation/tool observation (`v-dynptr-full-access-20261007-control/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-dynptr-full-access-20261007-control/bpf-kvm.log` | `diagnostic` | libbpf: prog 'dynptr_view_driver': BPF program load failed: -EACCES |
| `v-dynptr-full-access-20261007-control/bpf-kvm.log` | `diagnostic` | libbpf: prog 'dynptr_view_driver': failed to load: -EACCES |
| `v-dynptr-full-access-20261007-control/bpf-kvm.log` | `diagnostic` | libbpf: failed to load object '/closure.o' |
| `v-dynptr-full-access-20261007-control/final-closure.tsv` | `counts.kind.definition` | 6 |
| `v-dynptr-full-access-20261007-control/final-closure.tsv` | `counts.kind.direct` | 7 |
| `v-dynptr-full-access-20261007-control/final-closure.tsv` | `rows` | 13 |


[Key extract](v-dynptr-full-access-20261007-control.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 53 regular members; 30 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `cbdec426`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
