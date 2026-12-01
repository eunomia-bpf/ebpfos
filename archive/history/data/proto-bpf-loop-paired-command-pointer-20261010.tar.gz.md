# proto-bpf-loop-paired-command-pointer-20261010.tar.gz

Recorded 2026-10-10 from `results/proto-bpf-loop-paired-command-pointer-20261010.tar.gz`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bpf-loop-paired-command-pointer/README.md](../../../experiments/proto/archive/loops/bpf-loop-paired-command-pointer/README.md):

> **Data/raw:** `results/proto-bpf-loop-paired-command-pointer-20261010/`.
> This analysis cites the one run; adjacent CSVs retain its key data, together
> below 1 MB. Sources, compiler output, KVM output, full stock logs, public
> code dumps and generated work are compressed. Compressed raw remains;
> byte-exact archived uncompressed work retires only after the analysis and
> extracts are pushed. No canonical IR/BTF/image copy, product/kernel edit,
> bytecode rewriting or whole-image batch. WK's guest helper transports only
> this fixture.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-paired-command-pointer-20261010/parameters.json.gz`: count_widths[0]=64
- `proto-bpf-loop-paired-command-pointer-20261010/parameters.json.gz`: count_widths[1]=64
- `proto-bpf-loop-paired-command-pointer-20261010/parameters.json.gz`: count_widths[2]=64
- `proto-bpf-loop-paired-command-pointer-20261010/results.json.gz`: verification.p31_guard_inline.statistics[0].total_states=17461
- `proto-bpf-loop-paired-command-pointer-20261010/results.json.gz`: verification.p32_guard_inline.statistics[0].total_states=20308
- `proto-bpf-loop-paired-command-pointer-20261010/results.json.gz`: verification.p33_guard_inline.statistics[0].total_states=20308

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 133 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-paired-command-pointer-20261010.tar.gz.001.csv](proto-bpf-loop-paired-command-pointer-20261010.tar.gz.001.csv).
