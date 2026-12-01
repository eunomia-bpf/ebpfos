# proto-bpf-loop-branch-count-range-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-branch-count-range-20261010`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto bpf loop branch count range 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-branch-count-range-20261010/checks.txt.gz`: libbpf: prog 'm63_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-branch-count-range-20261010/checks.txt.gz`: libbpf: prog 'm63_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-branch-count-range-20261010/parameters.json.gz`: counts[0]=0
- `proto-bpf-loop-branch-count-range-20261010/parameters.json.gz`: counts[1]=112
- `proto-bpf-loop-branch-count-range-20261010/results.json.gz`: verification.m63_guard_inline.statistics[0].total_states=31839
- `proto-bpf-loop-branch-count-range-20261010/results.json.gz`: verification.m127_guard_inline.statistics[0].total_states=31500
- `proto-bpf-loop-branch-count-range-20261010/results.json.gz`: verification.m255_guard_inline.statistics[0].total_states=32349

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

This KVM fixture compares branch-based circular traversals with visit masks from `m7` through `m255`, forward/backward/alternating/random walks and hot-input distributions. The [CSV](proto-bpf-loop-branch-count-range-20261010.001.csv) preserves the parameters, admission verdicts, native/BPF comparisons and verifier statistics. The smaller `m7`, `m15` and `m31` forms are admitted; the larger forms hit the processed-instruction limit. Their equal recorded entry size does not imply equal verifier cost. This remains an untimed fixture result, with no Linux-function or whole-kernel admission gain.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 157 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-branch-count-range-20261010.001.csv](proto-bpf-loop-branch-count-range-20261010.001.csv).
