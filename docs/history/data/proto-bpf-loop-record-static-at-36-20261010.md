# proto-bpf-loop-record-static-at-36-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-record-static-at-36-20261010`. Run date 2026-10-10 (name); lane PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/bpf-loop-record-static-at-36/README.md](../../../experiments/proto/bpf-loop-record-static-at-36/README.md):

> **Data/raw:** `results/proto-bpf-loop-record-static-at-36-20261010/`.
> This analysis and adjacent CSVs (443,671 bytes total) cover one KVM run and
> host code/BTF diagnostics. Prior raw is
> `results/proto-bpf-loop-record-static-at-35-20261010/` and
> `results/proto-bpf-loop-record-nonnull-work-20261010/`, covered by their
> bound-35 and
> bound-40 native controls reports.
> The earlier global-36 raw is
> `results/proto-bpf-loop-record-pointer-smaller-bounds-20261010/`, analyzed
> there.
> Compressed sources/build output, complete stock logs, KVM output, public
> BPF/JIT dumps and byte-exact archived scratch remain. Only archived scratch
> retires after analysis/extracts are pushed; compressed raw stays.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-record-static-at-36-20261010/checks.txt.gz`: libbpf: prog 'n36_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-record-static-at-36-20261010/checks.txt.gz`: libbpf: prog 'n36_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-record-static-at-36-20261010/parameters.json.gz`: count_widths[0]=64
- `proto-bpf-loop-record-static-at-36-20261010/parameters.json.gz`: count_widths[1]=64
- `proto-bpf-loop-record-static-at-36-20261010/parameters.json.gz`: counts[0]=0
- `proto-bpf-loop-record-static-at-36-20261010/btf-functions.csv.gz`: numeric.arg_count.min=1.0
- `proto-bpf-loop-record-static-at-36-20261010/btf-functions.csv.gz`: numeric.arg_count.max=2.0
- `proto-bpf-loop-record-static-at-36-20261010/btf-functions.csv.gz`: numeric.arg_count.sum=20.0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 80 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-record-static-at-36-20261010.001.csv](proto-bpf-loop-record-static-at-36-20261010.001.csv).
