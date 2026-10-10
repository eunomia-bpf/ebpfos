# docs-cleanup-futex-partial-requeue-rollback-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-partial-requeue-rollback-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/futex-partial-requeue-rollback/README.md](../../../experiments/proto/futex-partial-requeue-rollback/README.md):

> Compressed raw logs, commands and checked analysis.
> One input-device notice split record 7; `analysis.json` records exact removal
> only from parsing view and checks all records. Raw/runner's partial summary
> unchanged; results untracked, image read in place, temporary executable/initramfs
> removed; no batch.
> Full report/reproduction.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: counts would miss this failed restoration.
- `current-report.md`: identity/position; equal words/counts miss failed restoration.
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: **Result:** all 32 diagnostic cases passed; all 192 threads joined and final
- `current-report.md`: **Result:** 32 cases pass; 192 threads joined; final wakes find zero registrations.
- `current-report.md`: only from parsing view and checks all records. Raw/runner's partial summary

The extract contains 18 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-futex-partial-requeue-rollback-20261010.tar.gz.001.csv](docs-cleanup-futex-partial-requeue-rollback-20261010.tar.gz.001.csv).
