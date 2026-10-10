# p-inline-carry-20261008.tar.gz

Reviewed 2026-10-10 from `results/p-inline-carry-20261008.tar.gz`; named run date 2026-10-08. No new execution.

## Scope

Retained p inline carry 20261008 experiment output.
Original experiment context: [2026-10-10-p-inline-asm-rounds.md](../../../docs/history/2026-10-10-p-inline-asm-rounds.md).

Recorded invocation/tool observation (`p-inline-carry-20261008/llvm-version.txt`):

18.1.3

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `p-inline-carry-20261008/wk.log` | `diagnostic` | KVM batch complete; admitted 0 |
| `p-inline-carry-20261008/wk.log` | `diagnostic` | {"scope": "all emitted assembly definitions; not a whole-image headline", "lifted": 21, "compiled": 19, "admitted": 0, "wk_build": "/workspaces/repository/.build/p-asm-carry-wk", "tools_rebuilt": true, "assembly_archive" |
| `p-inline-carry-20261008/controls.log` | `diagnostic` | FAIL: test_carry_arithmetic_and_ordinary_memory_reads (__main__.InlineConstraints.test_carry_arithmetic_and_ordinary_memory_reads) |
| `p-inline-carry-20261008/controls.log` | `diagnostic` | FAILED (failures=1) |
| `p-inline-carry-20261008/wk-replay.log` | `diagnostic` | {'scope': 'all emitted assembly definitions; not a whole-image headline', 'lifted': 21, 'compiled': 19, 'admitted': 7, 'wk_build': '/workspaces/repository/.build/p-asm-carry-wk', 'tools_rebuilt': True, 'assembly_archive' |
| `p-inline-carry-20261008/wk-replay.log` | `diagnostic` | blake2s_compress_ssse3 True verifier_failure False R1 invalid mem access 'mem_or_null' |


[Key extract](p-inline-carry-20261008.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 23 regular members; 18 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `1122a547`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
