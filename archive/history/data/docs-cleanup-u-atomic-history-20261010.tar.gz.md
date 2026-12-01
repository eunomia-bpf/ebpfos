# docs-cleanup-u-atomic-history-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-u-atomic-history-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/ATOMIC-RAW.md](../../archive/experiments/u-imports/ATOMIC-RAW.md):

> Full technical record, raw paths and historical next step preserves the original report. Its removed loader is linked at the original source commit; it is not a current recipe. Preservation/reference audit. Retirement lesson.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: atomic effect calls rejected because the raw tracepoint hook did not register
- `original-report.md`: types. Six loaded, seven failed. The two targeted first failures moved from
- `original-report.md`: "calling kernel function ... is not allowed" to "args#0 pointer type UNKNOWN
- `current-report.md`: Two targeted failures moved from permission denial to unsupported typed-pointer arguments. The remaining failures were missing extern BTF and read-only fields. An earlier harness attempt returned `EINVAL` for sleepable raw-tracepoint flags. These observations used the development kernel and are not matching-image BusyBox execution.
- `docs-cleanup-u-atomic-history-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-u-atomic-history-20261010.tar.gz:artifact-counts`: member_bytes=4441

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-u-atomic-history-20261010.tar.gz.001.csv](docs-cleanup-u-atomic-history-20261010.tar.gz.001.csv).
