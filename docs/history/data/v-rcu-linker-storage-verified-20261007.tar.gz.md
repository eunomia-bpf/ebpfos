# v-rcu-linker-storage-verified-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-rcu-linker-storage-verified-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v rcu linker storage verified 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-RCU-DEPENDENCIES.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-DEPENDENCIES.md), [TYPE-CLOSURE-RCU-STORAGE.md](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-STORAGE.md).

Recorded invocation/tool observation (`v-rcu-linker-storage-verified-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Source selection failed with return code -6; all-source caller selection returned 3. Stock admission and KVM execution were not attempted; RCU read-side completion is false and newly admitted Linux functions is zero.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-rcu-linker-storage-verified-20261007/summary.json` | `caller_projection.functions\[0].failure` |  |
| `v-rcu-linker-storage-verified-20261007/summary.json` | `new_linux_admitted_functions` | 0 |
| `v-rcu-linker-storage-verified-20261007/lifting.json` | `functions\[0].failure` |  |
| `v-rcu-linker-storage-verified-20261007/all-callers.json` | `functions\[0].failure` | C ABI call or return requires a clear direction flag |
| `v-rcu-linker-storage-verified-20261007/machine-closure.tsv` | `counts.kind.definition` | 1 |
| `v-rcu-linker-storage-verified-20261007/machine-closure.tsv` | `counts.kind.inline_assembly` | 7 |


[Key extract](v-rcu-linker-storage-verified-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 70 regular members; 22 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `630a0f33`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
