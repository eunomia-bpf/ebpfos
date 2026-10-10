# p-local-arithmetic-global-kvm-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-local-arithmetic-global-kvm-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p local arithmetic global kvm 20261008 experiment output.
Original experiment context: [2026-10-08-assembly-batch-before-short-report.md](../../../docs/history/2026-10-08-assembly-batch-before-short-report.md), [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md), [source-alignment-versus-verifier-storage.md](../../../docs/lessons/source-alignment-versus-verifier-storage.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The original scoped control reports 1024 paired cases and 0 differences. Stock fixture load is recorded as True; canonical stock load is False. These are original control verdicts, not whole-image WK counts.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-local-arithmetic-global-kvm-20261008/summary.json` | `differences` | 0 |
| `p-local-arithmetic-global-kvm-20261008/summary.json` | `paired_cases` | 1024 |
| `p-local-arithmetic-global-kvm-20261008/bpf-verifier.log` | `diagnostic` | processed 891 insns (limit 1000000) max_states_per_insn 1 total_states 20 peak_states 20 mark_read 0 |
| `p-local-arithmetic-global-kvm-20261008/admission-verifier.log` | `diagnostic` | processed 891 insns (limit 1000000) max_states_per_insn 1 total_states 20 peak_states 20 mark_read 0 |


[Key extract](p-local-arithmetic-global-kvm-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 22 regular members; 17 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `2b3952cf`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
