# docs-cleanup-timer-deadline-migration-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-timer-deadline-migration-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/timer-deadline-migration/README.md](../../../experiments/proto/timer-deadline-migration/README.md):

> Raw console/build/identity logs, commands and analysis.
> Image read in place; temporary module/initramfs removed; no whole-image batch.
> Full record and command.
> Deadline-state lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Eight cases per sequence: unchanged; restart the full relative timeout;
- `original-report.md`: **Result.** All 40 cases passed without warnings. All callback timestamps
- `original-report.md`: | Restart full timeout | Deadline moved 51.21–52.17 ms; callback 51.33–52.31 ms after original deadline |
- `current-report.md`: All 40 cases pass without warnings. Every callback occurs on/after its armed
- `current-report.md`: the timeout extends the wait; overdue notification still needs delivery.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |

The extract contains 21 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-timer-deadline-migration-20261010.tar.gz.001.csv](docs-cleanup-timer-deadline-migration-20261010.tar.gz.001.csv).
