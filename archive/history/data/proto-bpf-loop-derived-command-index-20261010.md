# proto-bpf-loop-derived-command-index-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-derived-command-index-20261010`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The fixture compares a separately advanced command index with one derived from a wide descending count, using guarded bounds 31, 32 and 33 and inline dispatch. Both forms admit at 31/32 and reject at 33 when the unchanged processed-instruction limit is exhausted. Their saved verifier statistics and generated instruction/JIT sizes agree pairwise; the source-form change therefore gives no measured admission gain here. The CSV preserves the fixture parameters, admitted native/BPF oracle batches and rejected load tails. Rejected processed counters describe where analysis stopped, not a completed verification cost. This is bounded fixture evidence, with no Linux whole-image gain or boot claim.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-derived-command-index-20261010/checks.txt.gz`: libbpf: prog 'c33_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-derived-command-index-20261010/checks.txt.gz`: libbpf: prog 'c33_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-derived-command-index-20261010/parameters.json.gz`: count_widths[0]=64
- `proto-bpf-loop-derived-command-index-20261010/parameters.json.gz`: count_widths[1]=64
- `proto-bpf-loop-derived-command-index-20261010/parameters.json.gz`: count_widths[2]=64
- `proto-bpf-loop-derived-command-index-20261010/results.json.gz`: verification.d31_guard_inline.statistics[0].total_states=12616
- `proto-bpf-loop-derived-command-index-20261010/results.json.gz`: verification.d32_guard_inline.statistics[0].total_states=21053
- `proto-bpf-loop-derived-command-index-20261010/results.json.gz`: verification.d33_guard_inline.statistics[0].total_states=32627

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 173 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-derived-command-index-20261010.001.csv](proto-bpf-loop-derived-command-index-20261010.001.csv).
