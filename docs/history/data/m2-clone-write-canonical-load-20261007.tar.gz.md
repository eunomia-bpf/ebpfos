# m2-clone-write-canonical-load-20261007.tar.gz

Reviewed 2026-10-10 from `results/m2-clone-write-canonical-load-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained m2 clone write canonical load 20261007 experiment output.
Original experiment context: [m2-closure-measurement-rounds.md](../../../docs/history/m2-closure-measurement-rounds.md).

No invocation was recovered from selected text; file labels identify scope, with original analysis linked where available. Tool/image identity is unknown unless recorded in the CSV.

The canonical stock load processed 573 instructions. The original join first refused incorrect CPU/completion marker names, then accepted recorded `U_WRITE_CPUS=4` and `U_WRITE_RC=0`. No KVM execution was repeated by that reporting correction.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `m2-clone-write-canonical-load-20261007/canonical.json` | `count` | 1012 |
| `m2-clone-write-canonical-load-20261007/stock-verifier.log` | `diagnostic` | processed 573 insns (limit 1000000) max_states_per_insn 4 total_states 51 peak_states 51 mark_read 0 |
| `m2-clone-write-canonical-load-20261007/join-diagnostic.txt` | `diagnostic` | Initial report invocation used incorrect U CPU/completion marker names and was refused. Correct recorded markers U_WRITE_CPUS=4 and U_WRITE_RC=0 pass the generic evidence join; no KVM execution repeated or counted by thi |
| `m2-clone-write-canonical-load-20261007/joined-outcomes.json` | `results[0].compiled_source_functions[0]` | is_mergeable_anon_vma |
| `m2-clone-write-canonical-load-20261007/joined-outcomes.json` | `results[0].compiled_source_functions[1]` | reusable_anon_vma |
| `m2-clone-write-canonical-load-20261007/joined-outcomes.json` | `results[0].admitted_source_functions[0]` | is_mergeable_anon_vma |

[Key extract](m2-clone-write-canonical-load-20261007.tar.gz.key.csv): 565 rows, 73,347 bytes. It retains selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 11 regular members; 8 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

DA removed the raw after the analysis and CSV were pushed (recorded publication `e29c0cba`); the shared inventory records 2,453,504 allocated bytes freed. The historical raw path above identifies the original run; the committed key extract remains available.

