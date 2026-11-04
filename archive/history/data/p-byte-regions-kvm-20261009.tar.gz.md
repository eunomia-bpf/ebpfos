# p-byte-regions-kvm-20261009.tar.gz

Reviewed 2026-10-10 from `results/p-byte-regions-kvm-20261009.tar.gz`; named run date 2026-10-09. No new execution.

## Scope

Retained p byte regions kvm 20261009 experiment output.

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The recorded narrow-byte bitwise KVM control covers OR/AND/XOR immediate and register masks: 1,024 native/BPF paired cases, zero differences. A retained-output reread confirms all 1,024 CASE records agree and their case IDs are unique. BPF and canonical admission logs explicitly report WRITE_ADMITTED; native Linux ran separately. Observable scope includes full words and neighboring fields. This is a bounded control, not a concurrency-stress proof or a whole-image admission increase.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-byte-regions-kvm-20261009/summary.json` | `differences` | 0 |
| `p-byte-regions-kvm-20261009/summary.json` | `paired_cases` | 1024 |
| `p-byte-regions-kvm-20261009/bpf-verifier.log` | `diagnostic` | processed 954 insns (limit 1000000) max_states_per_insn 3 total_states 68 peak_states 68 mark_read 0 |
| `p-byte-regions-kvm-20261009/admission-verifier.log` | `diagnostic` | processed 954 insns (limit 1000000) max_states_per_insn 3 total_states 68 peak_states 68 mark_read 0 |


[Key extract](p-byte-regions-kvm-20261009.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 20 regular members; 15 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `09d2481f`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
