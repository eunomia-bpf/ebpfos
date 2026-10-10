# v-assembly-closure-20261007.tar.gz

Reviewed 2026-10-10 from `results/v-assembly-closure-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained v assembly closure 20261007 experiment output.
Original experiment context: [2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md), [TYPE-CLOSURE-ASSEMBLY-DEPS.md](../../../experiments/v-verifier/TYPE-CLOSURE-ASSEMBLY-DEPS.md).

Recorded invocation/tool observation (`v-assembly-closure-20261007/compiler-version.txt`):

Ubuntu clang version 18.1.3 (1ubuntu1)

Host-only assembly closure control: 200,000 paired cases and zero differences, eight positive selections and six final failed selections without output. Newly admitted Linux functions and KVM paired cases are both zero; earlier five-failure cohorts remain separately recorded.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `v-assembly-closure-20261007/unit/summary.json` | `differences` | 0 |
| `v-assembly-closure-20261007/final-unit/summary.json` | `differences` | 0 |
| `v-assembly-closure-20261007/source-unit/summary.json` | `differences` | 0 |
| `v-assembly-closure-20261007/unit/summary.json` | `host_paired_cases` | 200000 |
| `v-assembly-closure-20261007/unit/summary.json` | `kvm_paired_cases` | 0 |
| `v-assembly-closure-20261007/final-unit/summary.json` | `host_paired_cases` | 200000 |


[Key extract](v-assembly-closure-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 281 regular members; 215 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `630a0f33`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
