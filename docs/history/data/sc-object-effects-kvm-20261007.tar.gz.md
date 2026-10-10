# sc-object-effects-kvm-20261007.tar.gz

Reviewed 2026-10-10 from `results/sc-object-effects-kvm-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained sc object effects kvm 20261007 experiment output.
Original experiment context: [2026-10-10-sc-static-calls-rounds.md](../../../docs/history/2026-10-10-sc-static-calls-rounds.md), [OBJECT-EFFECTS.md](../../../experiments/sc-static-calls/OBJECT-EFFECTS.md), [OPS-CLOSURE-TEST.md](../../../experiments/sc-static-calls/OPS-CLOSURE-TEST.md).

Recorded invocation/tool observation (`sc-object-effects-kvm-20261007/llc-version.log`):

Ubuntu LLVM version 18.1.3

The recorded fixture summary reports canonical stock admission, 7168 paired cases and 0 differences. Configured source credit added is 0; live component republication was not tested. This is the original private control, not current whole-image admission.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `sc-object-effects-kvm-20261007/summary.json` | `differences` | 0 |
| `sc-object-effects-kvm-20261007/summary.json` | `paired_cases` | 7168 |
| `sc-object-effects-kvm-20261007/bpf-verifier.log` | `diagnostic` | processed 311 insns (limit 1000000) max_states_per_insn 2 total_states 36 peak_states 36 mark_read 0 |
| `sc-object-effects-kvm-20261007/canonical-verifier.log` | `diagnostic` | processed 311 insns (limit 1000000) max_states_per_insn 2 total_states 36 peak_states 36 mark_read 0 |


[Key extract](sc-object-effects-kvm-20261007.tar.gz.key.csv): 455 rows, 39,935 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 78 regular members; 28 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `78b69b72`); 17,850,368 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
