# u-inode-count-closures-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-inode-count-closures-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u inode count closures 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md), [2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md), [INODE-COUNT-CLOSURES.md](../../../experiments/u-imports/INODE-COUNT-CLOSURES.md).

Recorded invocation/tool observation (`results/u-inode-count-closures-20261007/compiler.log`):

Ubuntu clang version 18.1.3 (1ubuntu1)

The original recorded control covers `inode_set_bytes`, `__inode_add_bytes`, `__inode_sub_bytes`. Its summary records 3 compiled, 3 admitted, 1024 cases, 0 differences. Recorded scope: private source-layout fixtures in caller context; shared-object authority unproven.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `results/u-inode-count-closures-20261007/summary.json` | `compiled` | 3 |
| `results/u-inode-count-closures-20261007/summary.json` | `admitted` | 3 |
| `results/u-inode-count-closures-20261007/summary.json` | `cases` | 1024 |
| `results/u-inode-count-closures-20261007/summary.json` | `differences` | 0 |
| `results/u-inode-count-closures-20261007/audit.tsv` | `rows` | 0 |
| `results/u-inode-count-closures-20261007/writes.tsv` | `numeric_float_summary.bytes.count` | 9 |


[Key extract](u-inode-count-closures-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 33 regular members; 33 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Published ledgers still name members inside this archive: [closure-outcomes.json](../../../experiments/m2-busybox-set/closure-outcomes.json). Their member-specific evidence references have not been remapped to committed extracts, so this raw is retained.
