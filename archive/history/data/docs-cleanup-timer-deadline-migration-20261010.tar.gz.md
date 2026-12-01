# docs-cleanup-timer-deadline-migration-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-timer-deadline-migration-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/timer-deadline-migration/README.md](../../../experiments/proto/archive/runtime/timer-deadline-migration/README.md):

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
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `docs-cleanup-timer-deadline-migration-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-timer-deadline-migration-20261010.tar.gz:artifact-counts`: member_bytes=7963

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-timer-deadline-migration-20261010.tar.gz.001.csv](docs-cleanup-timer-deadline-migration-20261010.tar.gz.001.csv).
