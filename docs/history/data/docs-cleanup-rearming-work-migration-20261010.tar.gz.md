# docs-cleanup-rearming-work-migration-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-rearming-work-migration-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/rearming-work-migration/README.md](../../../experiments/proto/rearming-work-migration/README.md):

> Raw console/build logs, identities, commands and analysis.
> The existing kernel image was read in place; temporary module/initramfs files
> were removed. Full original and command.
> Workqueue-generation lesson.
> Preservation evidence.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-README.md`: | External enqueue while disabled | Not attempted | Rejected |
- `current-README.md`: | External enqueue while disabled | Not attempted | Rejected |
- `original-README.md`: there is no timeout-based assumption that flushing has already begun.
- `original-README.md`: while inspecting the result. Eight positive cases disable the work item,
- `original-README.md`: **Result.** All nine cases passed and the module unloaded without warnings.
- `current-README.md`: callbacks. All nine cases passed; module unload had no warnings.
- `current-README.md`: | Rule | Functions newly admitted | Differential test |

The extract contains 18 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-rearming-work-migration-20261010.tar.gz.001.csv](docs-cleanup-rearming-work-migration-20261010.tar.gz.001.csv).
