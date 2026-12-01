# proto-bpf-boolean-dispatch-hint-20261010

Recorded 2026-10-10 from `results/proto-bpf-boolean-dispatch-hint-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 4,292,608 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/dispatch/bpf-boolean-dispatch-hint/README.md](../../../experiments/proto/archive/dispatch/bpf-boolean-dispatch-hint/README.md):

> Raw: results/proto-bpf-boolean-dispatch-hint-20261010/,
> **3,894,539 bytes in 123 compressed files**: seven sources used for the run,
> compiler output, IR, objects/loader, complete KVM serial/archive, verifier
> statistics, per-function code/disassembly and the post-run inspection script.
> Uncompressed derived work retires only after this analysis and CSV extracts
> are pushed; compressed evidence remains. No canonical IR, BTF or image copy.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-boolean-dispatch-hint-20261010/parameters.json.gz`: counts[0]=0
- `proto-bpf-boolean-dispatch-hint-20261010/parameters.json.gz`: counts[1]=15
- `proto-bpf-boolean-dispatch-hint-20261010/parameters.json.gz`: counts[2]=112
- `proto-bpf-boolean-dispatch-hint-20261010/results.json.gz`: verification.hint_shared.statistics[0].total_states=2169
- `proto-bpf-boolean-dispatch-hint-20261010:artifact-counts`: regular_files=123
- `proto-bpf-boolean-dispatch-hint-20261010:artifact-counts`: member_bytes=3894539

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 123 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-boolean-dispatch-hint-20261010.001.csv](proto-bpf-boolean-dispatch-hint-20261010.001.csv).
