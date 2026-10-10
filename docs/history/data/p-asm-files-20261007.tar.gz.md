# p-asm-files-20261007.tar.gz

Reviewed 2026-10-10 from `results/p-asm-files-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained p asm files 20261007 experiment output.
Original experiment context: [2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md), [CENSUS.md](../../../experiments/p-asm-files/CENSUS.md).

Recorded invocation/tool observation (`p-asm-files-20261007/compiler.txt`):

Ubuntu clang version 18.1.3 (1ubuntu1)

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-asm-files-20261007/census.json` | `decode_failures` | 0 |
| `p-asm-files-20261007/objects.tsv` | `rows` | 111 |
| `p-asm-files-20261007/page-open.json` | `functions\[0].failure` | wider alias of a narrow caller operand is unbound |
| `p-asm-files-20261007/page-open.json` | `functions\[1].failure` | Linux section semantics remain open: .rela__ex_table |
| `p-asm-files-20261007/entry-open.json` | `functions\[0].failure` | Linux section semantics remain open: .rela.altinstructions |
| `p-asm-files-20261007/entry-open.json` | `functions\[1].failure` | Linux section semantics remain open: .rela__ex_table |


[Key extract](p-asm-files-20261007.tar.gz.key.csv): 189 rows, 17,318 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 32 regular members; 30 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw retained: 2 extraction limitations. p-asm-files-20261007/canonical-weights-graph.json: JSON not parseable; no verdict inferred. p-asm-files-20261007/objects.tsv: column meanings unknown; row count includes the first positional record. Full limitation fields are in the CSV.

