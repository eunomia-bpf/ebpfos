# p-asm-memory-roundtrips-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-memory-roundtrips-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm memory roundtrips 20261007 experiment output.
Original experiment context: [pointer-identities.md](../../../docs/idioms/pointer-identities.md), [pointer-roundtrip-origin.md](../../../docs/lessons/pointer-roundtrip-origin.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-memory-roundtrips-20261007/native-lift-diagnostic.json` | `differences` | 0 |
| `p-asm-memory-roundtrips-20261007/lift.json` | `functions\[0].failure` |  |
| `p-asm-memory-roundtrips-20261007/lift-set.json` | `functions\[0].failure` |  |
| `p-asm-memory-roundtrips-20261007/bpf-verifier.log` | `diagnostic` | processed 5441 insns (limit 1000000) max_states_per_insn 4 total_states 134 peak_states 67 mark_read 0 |
| `p-asm-memory-roundtrips-20261007/bpf-execution.log` | `diagnostic` | libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES |
| `p-asm-memory-roundtrips-20261007/bpf-execution.log` | `diagnostic` | libbpf: prog 'write_closure_driver': failed to load: -EACCES |


[Key extract](p-asm-memory-roundtrips-20261007.tar.gz.key.csv): 427 rows, 39,606 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 45 regular members; 42 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after analysis and CSV were pushed (commit `7993d234`); 282,624 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.
