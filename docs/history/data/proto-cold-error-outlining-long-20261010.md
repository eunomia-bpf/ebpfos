# proto-cold-error-outlining-long-20261010

Recorded 2026-10-10 from `results/proto-cold-error-outlining-long-20261010`. Run date 2026-10-10 (name); lane PROTO; stored allocation 1,896,448 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/cold-error-outlining/README.md](../../../experiments/proto/cold-error-outlining/README.md):

> 4,096-input raw logs/diagnostics/samples;
> 512-input raw records
> (compressed, about 3.6 MiB together). Image/library stay in place.
> Full record and command.
> Proof-work lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-cold-error-outlining-long-20261010/results.json.gz`: verification.inline_cold.statistics[0].total_states=596
- `proto-cold-error-outlining-long-20261010/results.json.gz`: verification.outlined_cold.statistics[0].total_states=596
- `proto-cold-error-outlining-long-20261010/results.json.gz`: bpf_stack_bytes.outlined_error=128
- `proto-cold-error-outlining-long-20261010/timing.txt.gz`: result cohort=rare name=outlined_cold cycles_per_iteration=12.010742 ticks_per_iteration=7.777344 samples=101 iterations=4096
- `proto-cold-error-outlining-long-20261010/timing.txt.gz`: result cohort=cold name=inline_cold cycles_per_iteration=106.691406 ticks_per_iteration=71.290527 samples=101 iterations=4096
- `proto-cold-error-outlining-long-20261010/timing.txt.gz`: result cohort=cold name=outlined_cold cycles_per_iteration=135.460205 ticks_per_iteration=97.249023 samples=101 iterations=4096

The extract contains 140 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-cold-error-outlining-long-20261010.001.csv](proto-cold-error-outlining-long-20261010.001.csv).
