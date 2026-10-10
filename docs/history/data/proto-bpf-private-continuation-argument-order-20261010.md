# proto-bpf-private-continuation-argument-order-20261010

Recorded 2026-10-10 from `results/proto-bpf-private-continuation-argument-order-20261010`. Run date 2026-10-10 (name); lane PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/bpf-private-continuation-argument-order/README.md](../../../experiments/proto/bpf-private-continuation-argument-order/README.md):

> **Raw:** `results/proto-bpf-private-continuation-argument-order-20261010/`. This
> analysis and 13 adjacent CSVs (16,990 bytes total) cover the successful KVM run
> and host build/code diagnostics. Full stock logs, KVM output, nine source
> snapshots, BPF/native/JIT code and byte-exact archived scratch remain compressed.
> Only archived duplicate scratch retires after the analysis and extracts are pushed.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-private-continuation-argument-order-20261010/checks.txt.gz`: libbpf: prog 'first40_entry': BPF program load failed: -E2BIG
- `proto-bpf-private-continuation-argument-order-20261010/checks.txt.gz`: libbpf: prog 'first40_entry': failed to load: -E2BIG
- `proto-bpf-private-continuation-argument-order-20261010/checks.txt.gz`: libbpf: failed to load object '/objects/0.o'
- `proto-bpf-private-continuation-argument-order-20261010/btf-functions.csv.gz`: numeric.arg_count.min=1.0
- `proto-bpf-private-continuation-argument-order-20261010/btf-functions.csv.gz`: numeric.arg_count.max=5.0
- `proto-bpf-private-continuation-argument-order-20261010/btf-functions.csv.gz`: numeric.arg_count.sum=72.0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 175 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 10.

Table format revision: 2.

CSV extracts: [proto-bpf-private-continuation-argument-order-20261010.001.csv](proto-bpf-private-continuation-argument-order-20261010.001.csv).
