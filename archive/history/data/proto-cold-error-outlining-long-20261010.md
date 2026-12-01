# proto-cold-error-outlining-long-20261010

Recorded 2026-10-10 from `results/proto-cold-error-outlining-long-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 1,896,448 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/cold-error-outlining/README.md](../../../experiments/proto/archive/native-abi/cold-error-outlining/README.md):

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
- `proto-cold-error-outlining-long-20261010/timing.txt.gz`: result cohort=cold name=outlined_cold cycles_per_iteration=135.460205 ticks_per_iteration=97.249023 samples=101 iterations=4096
- `proto-cold-error-outlining-long-20261010:artifact-counts`: regular_files=22
- `proto-cold-error-outlining-long-20261010:artifact-counts`: member_bytes=1814592

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-cold-error-outlining-long-20261010.001.csv](proto-cold-error-outlining-long-20261010.001.csv).
