# sc-static-fields-kvm-20261007.tar.gz

Reviewed 2026-10-10 from `results/sc-static-fields-kvm-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained sc static fields kvm 20261007 experiment output.
Original experiment context: [2026-10-10-sc-static-calls-rounds.md](../../../docs/history/2026-10-10-sc-static-calls-rounds.md), [CLOSURE-TEST.md](../../../experiments/sc-static-calls/CLOSURE-TEST.md).

Recorded invocation/tool observation (`sc-static-fields-kvm-20261007/llc-version.log`):

Ubuntu LLVM version 18.1.3

The original control reports canonical stock admission, 1024 cases and 0 differences. It adds 0 configured-source credit and does not test live rebinding/republication; these private controls do not establish an operational switching kernel.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-static-fields-kvm-20261007/summary.json` | `cases` | 1024 |
| `sc-static-fields-kvm-20261007/summary.json` | `differences` | 0 |
| `sc-static-fields-kvm-20261007/bpf-verifier-1.log` | `diagnostic` | processed 27 insns (limit 1000000) max_states_per_insn 1 total_states 2 peak_states 2 mark_read 0 |
| `sc-static-fields-kvm-20261007/bpf-verifier-0.log` | `diagnostic` | processed 27 insns (limit 1000000) max_states_per_insn 1 total_states 2 peak_states 2 mark_read 0 |
| `sc-static-fields-kvm-20261007/canonical-admission-verifier-1.log` | `diagnostic` | processed 27 insns (limit 1000000) max_states_per_insn 1 total_states 2 peak_states 2 mark_read 0 |
| `sc-static-fields-kvm-20261007/canonical-admission-verifier-0.log` | `diagnostic` | processed 27 insns (limit 1000000) max_states_per_insn 1 total_states 2 peak_states 2 mark_read 0 |


[Key extract](sc-static-fields-kvm-20261007.tar.gz.key.csv): 332 rows, 30,171 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 84 regular members; 34 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `4d1587c8`); 17,444,864 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
