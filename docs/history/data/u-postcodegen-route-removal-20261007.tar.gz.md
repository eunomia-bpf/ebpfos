# u-postcodegen-route-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-postcodegen-route-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u postcodegen route removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`u-postcodegen-route-removal-20261007/copy-host/identity.txt`):

60f76d276033278f72013c0d4374ad78aeaef34023ca1d5fc2394b147d4056e6  /workspaces/repository/.build/u-kfifo-copy-host/original.ll

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-postcodegen-route-removal-20261007/summary.txt` | `diagnostic` | C++ memory-copy pass builds; original and lowered host memmove fixture each pass 4352 cases. |
| `u-postcodegen-route-removal-20261007/summary.txt` | `diagnostic` | ELF/program-set and closure-entrypoint host checks pass; host BPF load permission failure is not an admission. |
| `u-postcodegen-route-removal-20261007/summary.txt` | `diagnostic` | Runtime reference model passes 100000 calls, no mixed versions; rollback controls pass. |
| `u-postcodegen-route-removal-20261007/summary.txt` | `diagnostic` | 170 M2 host tests pass on the current working checkout, including concurrent M2 work not committed by U. |
| `u-postcodegen-route-removal-20261007/summary.txt` | `diagnostic` | U source compiled/admitted/running unchanged 26/26/26 (+0 cleanup). Latest actual U file-mode KVM pilot: 3/3/3, 1024 paired cases/zero differences, canonical stock 7467 analyzed instructions/four JIT subprograms. |
| `u-postcodegen-route-removal-20261007/copy-host.log` | `diagnostic` | memmove_semantics=pass |


[Key extract](u-postcodegen-route-removal-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 18 regular members; 18 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
