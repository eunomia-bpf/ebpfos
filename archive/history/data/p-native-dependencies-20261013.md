# p-native-dependencies-20261013

Recorded 2026-10-10 from `results/p-native-dependencies-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-caller-dependencies-20261013.md](../../../experiments/p-asm-files/native-caller-dependencies-20261013.md):

> # Native caller dependency priority
>
> Raw: `results/p-native-dependencies-20261013/` (compressed). Full ranking CSV.
>
> | Dependency / rule | Native callers blocked | BusyBox paths | Newly admitted / test |
> |---|---:|---:|---|
> | `ktime_get`, `ktime_get_real_ts64`, `ktime_get_ts64` | 177 each | unavailable in frozen readback | Later native boundaries; no new entry tests |
> | `__vfs_getxattr` | 176 | 845 | Repair open: unattributed writes |
> | `save_fpregs_to_fpstate` | 176 | 845 | Declared assembly boundary; bulk registration only |
> | `__d_lookup_rcu_op_compare`, namespace reference helpers, `__wake_up_common` | 176 each | 844 each | Indirect target/effect closure remains open |
> | Automatic WK native-caller dependency ranking and durable top-20 CSV | — | Same-run join in future reports | 0 admissions; 27 host reporting controls pass; no differential/KVM |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-native-dependencies-20261013/host-tests.log.gz`: test_own_body_failures_group_causes_across_idiom_sets (test_native_callers.NativeCallers.test_own_body_failures_group_causes_across_idiom_sets) ... ok
- `p-native-dependencies-20261013/host-tests.log.gz`: test_retention_preserves_failure_feedback_for_later_rankings (test_native_callers.NativeCallers.test_retention_preserves_failure_feedback_for_later_rankings) ... ok
- `p-native-dependencies-20261013/writer-context.json.gz`: unattributed_by_reason.memory_intrinsic=1844
- `p-native-dependencies-20261013/writer-context.json.gz`: unattributed_by_reason.opaque_call_memory_effect=3974
- `p-native-dependencies-20261013/writer-context.json.gz`: unattributed_by_reason.opaque_indirect_memory_effect=1755
- `p-native-dependencies-20261013/matching-compiler-receipts.json.gz`: rows.zhaoxin_pmu_enable_event.row.admitted=false
- `p-native-dependencies-20261013/evidence-tests.log.gz`: test_failed_data_publication_preserves_old_raw_and_generated_objects (test_evidence.Evidence.test_failed_data_publication_preserves_old_raw_and_generated_objects) ... ok
- `p-native-dependencies-20261013/evidence-tests.log.gz`: test_startup_without_results_and_selected_guest_do_not_claim_loads (test_evidence.Evidence.test_startup_without_results_and_selected_guest_do_not_claim_loads) ... ok

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 11 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-dependencies-20261013.001.csv](p-native-dependencies-20261013.001.csv), [p-native-dependencies-20261013.002.csv](p-native-dependencies-20261013.002.csv), [p-native-dependencies-20261013.003.csv](p-native-dependencies-20261013.003.csv).
