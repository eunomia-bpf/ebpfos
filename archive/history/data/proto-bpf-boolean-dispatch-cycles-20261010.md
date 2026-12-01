# proto-bpf-boolean-dispatch-cycles-20261010

Recorded 2026-10-10 from `results/proto-bpf-boolean-dispatch-cycles-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 5,017,600 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/dispatch/bpf-boolean-dispatch-cycles/README.md](../../../experiments/proto/archive/dispatch/bpf-boolean-dispatch-cycles/README.md):

> Raw: results/proto-bpf-boolean-dispatch-cycles-20261010/,
> **4,527,426 bytes in 153 compressed files**: seven executed sources,
> compiler/IR/object output, loader, complete KVM serial/archive, all timing
> and semantic fields, verifier logs, public JIT and native disassembly, and
> the separately saved post-run inspection script. Archived uncompressed work
> retires only after analysis and extracts are pushed; compressed evidence
> remains. Canonical IR/BTF/image are never copied. The existing WK transport
> is used only to carry this small fixture into KVM.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-boolean-dispatch-cycles-20261010/audit.json.gz`: mismatch[0].cohort=zero
- `proto-bpf-boolean-dispatch-cycles-20261010/audit.json.gz`: mismatch[0].kind=bpf
- `proto-bpf-boolean-dispatch-cycles-20261010/parameters.json.gz`: counts[0]=0
- `proto-bpf-boolean-dispatch-cycles-20261010/parameters.json.gz`: counts[1]=112
- `proto-bpf-boolean-dispatch-cycles-20261010/parameters.json.gz`: target_counts.hot0[0]=228
- `proto-bpf-boolean-dispatch-cycles-20261010/results.json.gz`: verification.hint_shared.statistics[0].total_states=2169
- `proto-bpf-boolean-dispatch-cycles-20261010:artifact-counts`: regular_files=153
- `proto-bpf-boolean-dispatch-cycles-20261010:artifact-counts`: member_bytes=4527426

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 153 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-boolean-dispatch-cycles-20261010.001.csv](proto-bpf-boolean-dispatch-cycles-20261010.001.csv), [proto-bpf-boolean-dispatch-cycles-20261010.002.csv](proto-bpf-boolean-dispatch-cycles-20261010.002.csv), [proto-bpf-boolean-dispatch-cycles-20261010.003.csv](proto-bpf-boolean-dispatch-cycles-20261010.003.csv), [proto-bpf-boolean-dispatch-cycles-20261010.004.csv](proto-bpf-boolean-dispatch-cycles-20261010.004.csv), [proto-bpf-boolean-dispatch-cycles-20261010.005.csv](proto-bpf-boolean-dispatch-cycles-20261010.005.csv), [proto-bpf-boolean-dispatch-cycles-20261010.006.csv](proto-bpf-boolean-dispatch-cycles-20261010.006.csv), [proto-bpf-boolean-dispatch-cycles-20261010.007.csv](proto-bpf-boolean-dispatch-cycles-20261010.007.csv), [proto-bpf-boolean-dispatch-cycles-20261010.008.csv](proto-bpf-boolean-dispatch-cycles-20261010.008.csv), [proto-bpf-boolean-dispatch-cycles-20261010.009.csv](proto-bpf-boolean-dispatch-cycles-20261010.009.csv), [proto-bpf-boolean-dispatch-cycles-20261010.010.csv](proto-bpf-boolean-dispatch-cycles-20261010.010.csv), [proto-bpf-boolean-dispatch-cycles-20261010.011.csv](proto-bpf-boolean-dispatch-cycles-20261010.011.csv), [proto-bpf-boolean-dispatch-cycles-20261010.012.csv](proto-bpf-boolean-dispatch-cycles-20261010.012.csv).
