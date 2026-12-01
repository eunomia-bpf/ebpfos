# docs-cleanup-futex-word-migration-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-word-migration-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-word-migration/README.md](../../../experiments/proto/archive/process-versions/futex-word-migration/README.md):

> Compressed raw logs/commands/analysis. Record 12 parsing removes only the exact intervening input-device notice; raw console unchanged. Image read in place; temporary executable/initramfs removed; no whole-image batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: success. Retention, failed comparison and rollback update/wake the original and
- `original-report.md`: Forward requeue calls took 1.07–2.33 us; failed comparison 0.93–1.24 us;
- `original-report.md`: with `FUTEX_WAIT_PRIVATE` on the original word, with a one-second timeout.
- `original-report.md`: **Result:** all 40 cases passed their stated controls. The reference sees 8
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `docs-cleanup-futex-word-migration-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-futex-word-migration-20261010.tar.gz:artifact-counts`: member_bytes=7924

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-futex-word-migration-20261010.tar.gz.001.csv](docs-cleanup-futex-word-migration-20261010.tar.gz.001.csv).
