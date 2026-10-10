# docs-cleanup-bootstrap-btf-kfunc-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-bootstrap-btf-kfunc-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/bootstrap-btf-kfunc/README.md](../../../experiments/proto/bootstrap-btf-kfunc/README.md):

> The runner builds only this native test kernel and the four tiny components.
>
> Full report/reproduction.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | First five points, through immediately before registration | Returns 74565 | `-EACCES` (-13), call not allowed | `-EACCES` (-13), call not allowed |
- `current-report.md`: | First five points, through immediately before registration | Returns 74565 | `-EACCES` (-13), call not allowed | `-EACCES` (-13), call not allowed |
- `original-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `current-index.md`: | Cold error outlining | [Record](2026-10-10-proto-cold-error-outlining-rounds.md) |
- `original-report.md`: It runs admitted programs directly, without publishing file descriptors.
- `current-report.md`: preserved IRQ and preemption state. The invalid scopes were never executed.
- `current-report.md`: No kernel warning, oops or panic appeared. Console diagnostics make the boot
- `current-report.md`: config and build output, plus `summary.json` and the KVM command.

The extract contains 26 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-bootstrap-btf-kfunc-20261010.tar.gz.001.csv](docs-cleanup-bootstrap-btf-kfunc-20261010.tar.gz.001.csv).
