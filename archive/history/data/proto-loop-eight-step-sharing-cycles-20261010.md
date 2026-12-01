# proto-loop-eight-step-sharing-cycles-20261010

Recorded 2026-10-10 from `results/proto-loop-eight-step-sharing-cycles-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 4,046,848 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-eight-step-sharing-cycles/README.md](../../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/README.md):

> **Data/raw:** results.csv (16 rows), paired.csv
> (16), samples.csv (1,616), admission.csv
> (two), functions.csv (19), host-context.csv
> (one); together **293,165 bytes**.
> Raw: about
> 3.7 MiB compressed sources/commands, IR, objects, loader, complete KVM
> serial/archive, stock logs, native/JIT code, timings and post-run diagnostic.
> Initial and final extraction sources are retained. Uncompressed build files
> remain until this analysis and extracts are pushed; compressed evidence
> remains thereafter. Canonical inputs stay in place. One small KVM run;
> no whole-image batch or product edits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-loop-eight-step-sharing-cycles-20261010/audit.json.gz`: timings[0].total_states=2410
- `proto-loop-eight-step-sharing-cycles-20261010/audit.json.gz`: timings[1].total_states=2413
- `proto-loop-eight-step-sharing-cycles-20261010/audit.json.gz`: timings[2].total_states=
- `proto-loop-eight-step-sharing-cycles-20261010/results.json.gz`: verification.shared.statistics[0].total_states=2413
- `proto-loop-eight-step-sharing-cycles-20261010:artifact-counts`: regular_files=70
- `proto-loop-eight-step-sharing-cycles-20261010:artifact-counts`: member_bytes=3826750

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 70 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-loop-eight-step-sharing-cycles-20261010.001.csv](proto-loop-eight-step-sharing-cycles-20261010.001.csv), [proto-loop-eight-step-sharing-cycles-20261010.002.csv](proto-loop-eight-step-sharing-cycles-20261010.002.csv), [proto-loop-eight-step-sharing-cycles-20261010.003.csv](proto-loop-eight-step-sharing-cycles-20261010.003.csv), [proto-loop-eight-step-sharing-cycles-20261010.004.csv](proto-loop-eight-step-sharing-cycles-20261010.004.csv).
