# proto-bpf-loop-four-visit-groups-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-four-visit-groups-20261010`. Run date 2026-10-10 (name); lane PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/bpf-loop-four-visit-groups/README.md](../../../experiments/proto/bpf-loop-four-visit-groups/README.md):

> **Data/raw:** `results/proto-bpf-loop-four-visit-groups-20261010/`; this analysis
> and adjacent CSVs (together below 1 MB) cover one KVM run. Historical byte comparison
> cites `results/proto-bpf-loop-paired-kernel-next-bounds-20261010/`, analyzed by
> its report; the linked triple report covers its own raw. Compressed sources,
> compiler/KVM output, complete stock logs, public dumps and archived work remain.
> Byte-exact archived scratch retires only after analysis and extracts are pushed.
> No canonical IR/BTF/image copy or kernel/product edit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-four-visit-groups-20261010/checks.txt.gz`: libbpf: prog 'p36_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-four-visit-groups-20261010/checks.txt.gz`: libbpf: prog 'p36_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-four-visit-groups-20261010/loop-code.json.gz`: [0].first_verifier_count_mask=
- `proto-bpf-loop-four-visit-groups-20261010/loop-code.json.gz`: [0].first_negative_group_count=
- `proto-bpf-loop-four-visit-groups-20261010/loop-code.json.gz`: [0].last_negative_group_count=
- `proto-bpf-loop-four-visit-groups-20261010/results.json.gz`: verification.q34_guard_inline.statistics[0].total_states=29177
- `proto-bpf-loop-four-visit-groups-20261010/results.json.gz`: verification.q35_guard_inline.statistics[0].total_states=29177
- `proto-bpf-loop-four-visit-groups-20261010/results.json.gz`: verification.q36_guard_inline.statistics[0].total_states=29088

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 97 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-four-visit-groups-20261010.001.csv](proto-bpf-loop-four-visit-groups-20261010.001.csv).
