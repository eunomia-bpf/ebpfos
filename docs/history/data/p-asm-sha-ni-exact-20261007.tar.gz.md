# p-asm-sha-ni-exact-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-sha-ni-exact-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm sha ni exact 20261007 experiment output.
Original experiment context: [2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md), [assembly-sha256.md](../../../docs/idioms/assembly-sha256.md).

Recorded invocation/tool observation (`p-asm-sha-ni-exact-20261007/compiler-version.log`):

Ubuntu LLVM version 18.1.3

The original recorded control covers `sha256_ni_transform`. Its summary records 1024 paired cases, 0 differences. Recorded scope: private 128-byte state/guard and 128-byte source buffers; one/two full blocks; original caller contexts unmeasured.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-sha-ni-exact-20261007/summary.json` | `differences` | 0 |
| `p-asm-sha-ni-exact-20261007/summary.json` | `paired_cases` | 1024 |
| `p-asm-sha-ni-exact-20261007/summary.json` | `numeric_review_cases` | 1024 |
| `p-asm-sha-ni-exact-20261007/native-lift-diagnostic.json` | `differences` | 0 |
| `p-asm-sha-ni-exact-20261007/lift.json` | `functions\[0].failure` |  |
| `p-asm-sha-ni-exact-20261007/bpf-verifier.log` | `diagnostic` | processed 12770 insns (limit 1000000) max_states_per_insn 4 total_states 9 peak_states 9 mark_read 0 |


[Key extract](p-asm-sha-ni-exact-20261007.tar.gz.key.csv): 3,364 rows, 407,544 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 85 regular members; 73 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `78b69b72`); 5,177,344 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
