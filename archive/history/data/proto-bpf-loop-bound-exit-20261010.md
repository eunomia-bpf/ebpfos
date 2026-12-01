# proto-bpf-loop-bound-exit-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-bound-exit-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 4,997,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/bpf-loop-bound-exit/README.md](../../../experiments/proto/archive/loops/bpf-loop-bound-exit/README.md):

> **Data/raw:** Compressed raw output:
> results/proto-bpf-loop-bound-exit-20261010/.
> **17 adjacent CSVs total 569,243 bytes**:
> checks.csv (12,288 compact matches),
> native-checks.csv (2,048), oracle.csv
> (1,024 expected sums/final fields), inputs.csv (256 base
> records), permutations.csv (two),
> admission.csv (12), proof-delta.csv (six),
> functions.csv (114), native-functions.csv
> (ten), ir.csv (12), frontend.csv (12),
> code.csv (six), elf.csv (12),
> jit-entries.csv (12 corrected), stack.csv
> (29), execution.csv (one),
> inspection-correction.csv (12).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-bound-exit-20261010/parameters.json.gz`: counts[0]=0
- `proto-bpf-loop-bound-exit-20261010/parameters.json.gz`: counts[1]=112
- `proto-bpf-loop-bound-exit-20261010/audit.json.gz`: loads[0].total_states=2197
- `proto-bpf-loop-bound-exit-20261010/results.json.gz`: verification.early_hint_shared.statistics[0].total_states=2251
- `proto-bpf-loop-bound-exit-20261010:artifact-counts`: regular_files=218
- `proto-bpf-loop-bound-exit-20261010:artifact-counts`: member_bytes=4318347

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 218 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-bound-exit-20261010.001.csv](proto-bpf-loop-bound-exit-20261010.001.csv).
