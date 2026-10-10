# docs-cleanup-futex-unmap-restart-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-unmap-restart-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/futex-unmap-restart/README.md](../../../experiments/proto/futex-unmap-restart/README.md):

> **Next question:** does requeue preserve a waiter's bitset for selective wakes,
> including when its queue migration is rolled back?
>
> Full report/reproduction.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: preserve the surviving wait's timeout outcome or return a memory-access error?
- `current-report.md`: **Result:** all 30 cases passed; 60 child processes were reaped and 30 candidate
- `current-report.md`: | Original address at restart | Stop/continue | Outcome, 6/6 | Elapsed wait, ms |
- `current-report.md`: from their reference's own duration by −189.25 to +601.87 us; the large retained

The extract contains 21 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-futex-unmap-restart-20261010.tar.gz.001.csv](docs-cleanup-futex-unmap-restart-20261010.tar.gz.001.csv).
