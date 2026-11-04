# u-descriptor-route-removal-20261007.tar.gz

Reviewed 2026-10-10 from `results/u-descriptor-route-removal-20261007.tar.gz`; named run date 2026-10-07. No new execution.

## Scope

Retained u descriptor route removal 20261007 experiment output.
Original experiment context: [2026-10-06-transitional-removal.md](../../../docs/history/2026-10-06-transitional-removal.md).

Recorded invocation/tool observation (`u-descriptor-route-removal-20261007/identities.txt`):

Ubuntu clang version 18.1.3 (1ubuntu1)

This is the original diagnostic/reporting output named by the archive. Its selected counts, tool observations and failures are retained in the CSV; no guest success or differential result is inferred from an exit status or verifier processing line.

## Observations

| Raw member | Recorded field | Value |
|---|---|---|
| `u-descriptor-route-removal-20261007/summary.txt` | `diagnostic` | Extent controls: five accepted exact-bound/offset cases; unbounded extent, wrong offset and absent initializer refused. |
| `u-descriptor-route-removal-20261007/summary.txt` | `diagnostic` | Initial C++ missing-include failure retained; corrected current build and controls pass. |
| `u-descriptor-route-removal-20261007/summary.txt` | `diagnostic` | ELF/program-set and closure-entrypoint host checks pass. Host load permission failures are diagnostics, not admissions. |
| `u-descriptor-route-removal-20261007/summary.txt` | `diagnostic` | Runtime reference model: 100000 calls, zero mixed versions; rollback controls pass. M2 host tests: 169 pass on current working checkout. |
| `u-descriptor-route-removal-20261007/summary.txt` | `diagnostic` | No kernel change and no new KVM run. U compiled/admitted/running remains 26/26/26 (+0 cleanup). |
| `u-descriptor-route-removal-20261007/runtime-model.log` | `diagnostic` | COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6 |


[Key extract](u-descriptor-route-removal-20261007.tar.gz.key.csv): selected summary fields, table counts/distributions and diagnostic statements with source members. Large input/name lists retain counts; per-function tables over 100 rows retain outcome distributions rather than all rows. Numeric table aggregates are explicitly labelled as floating-point summaries.

Historical summary counts are recorded statements, not current WK admission. Source inventories and host compilation are diagnostics. Guest boot/output establishes only the original executed control; no success is inferred from process exit alone. Fixture results do not add Linux coverage, establish boot/BusyBox, or prove general equivalence.

Inspection streamed 45 regular members; 45 selected text observations. Images, IR/BTF and objects were not copied. Logs were streamed in full; selected key lines retain source line numbers. JSON over 32 MB and other non-log structured text over 2 MB remains unreviewed. Other text coordinates follow ANSI removal and CR-to-newline normalization, not byte positions.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `375525a9`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
