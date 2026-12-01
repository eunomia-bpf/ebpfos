# proto-loop-volatile-remainder-cycles-20261010

Recorded 2026-10-10 from `results/proto-loop-volatile-remainder-cycles-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 4,042,752 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/loops/loop-volatile-remainder-cycles/README.md](../../../experiments/proto/archive/loops/loop-volatile-remainder-cycles/README.md):

> **Data/raw:** results.csv (24 rows), paired.csv
> (36), samples.csv (2,424), admission.csv
> (three), and functions.csv (13). All extracts together
> are under 0.5 MiB. Raw:
> results/proto-loop-volatile-remainder-cycles-20261010/,
> about 3.7 MiB compressed sources, commands, IR, objects, native/JIT code,
> complete KVM serial/archive, verifier logs and timings. Originals remain
> until this analysis and extracts are pushed; compressed evidence remains
> thereafter. Initial and final extractor sources are retained. Canonical
> IR/BTF/image stay in place; no whole-image batch or product edits.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-loop-volatile-remainder-cycles-20261010/audit.json.gz`: timings[0].total_states=5506
- `proto-loop-volatile-remainder-cycles-20261010/audit.json.gz`: timings[1].total_states=5510
- `proto-loop-volatile-remainder-cycles-20261010/audit.json.gz`: timings[2].total_states=5510
- `proto-loop-volatile-remainder-cycles-20261010/results.json.gz`: verification.chunks.statistics[0].total_states=5510
- `proto-loop-volatile-remainder-cycles-20261010:artifact-counts`: regular_files=61
- `proto-loop-volatile-remainder-cycles-20261010:artifact-counts`: member_bytes=3848785

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 61 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-loop-volatile-remainder-cycles-20261010.001.csv](proto-loop-volatile-remainder-cycles-20261010.001.csv), [proto-loop-volatile-remainder-cycles-20261010.002.csv](proto-loop-volatile-remainder-cycles-20261010.002.csv), [proto-loop-volatile-remainder-cycles-20261010.003.csv](proto-loop-volatile-remainder-cycles-20261010.003.csv), [proto-loop-volatile-remainder-cycles-20261010.004.csv](proto-loop-volatile-remainder-cycles-20261010.004.csv), [proto-loop-volatile-remainder-cycles-20261010.005.csv](proto-loop-volatile-remainder-cycles-20261010.005.csv).
