# p-sha-alias-kvm-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-sha-alias-kvm-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p sha alias kvm 20261008 experiment output.

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The original scoped control reports 1024 paired cases and 0 differences. Stock fixture load is recorded as True; canonical stock load is True. These are original control verdicts, not whole-image WK counts.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-sha-alias-kvm-20261008/summary.json` | `differences` | 0 |
| `p-sha-alias-kvm-20261008/summary.json` | `paired_cases` | 1024 |
| `p-sha-alias-kvm-20261008/bpf-verifier.log` | `diagnostic` | processed 17789 insns (limit 1000000) max_states_per_insn 14 total_states 203 peak_states 150 mark_read 0 |
| `p-sha-alias-kvm-20261008/assembly-report.json` | `functions\[0].abi_failure` |  |
| `p-sha-alias-kvm-20261008/assembly-report.json` | `functions\[0].decode_failure` |  |
| `p-sha-alias-kvm-20261008/assembly-report.json` | `functions\[0].failure` |  |


[Key extract](p-sha-alias-kvm-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 32 regular members; 22 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained while the active P report publisher still cites it: [publish-configured-image.py](../../../experiments/p-asm-files/publish-configured-image.py). The publisher references have not yet been migrated to the committed data record.
