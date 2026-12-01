# proto-bpf-loop-paired-command-visits-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-paired-command-visits-20261010`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The completed KVM fixture compares one and two command visits per countdown iteration, with wide captured counts, inline branch dispatch and guarded bounds 31/32/33. Both forms admit at 31/32; the paired form also admits at 33 where single visits exhaust the unchanged verifier instruction limit. Pairing is not uniformly cheaper: its processed-instruction count is higher at bound 31 and lower at 32. The CSV preserves parameters, load statistics, failed tails and admitted native/BPF oracle observations. Counters from rejected loads measure the analysis stop, not completed verification cost. This result concerns bounded circular-traversal fixtures, with no Linux whole-image gain or general loop-transformation proof. The earlier record captured preparation; this refresh reads the completed saved outputs and runs no compiler or guest.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-paired-command-visits-20261010/checks.txt.gz`: libbpf: prog 'c33_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-paired-command-visits-20261010/checks.txt.gz`: libbpf: prog 'c33_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-paired-command-visits-20261010/parameters.json.gz`: count_widths[0]=64
- `proto-bpf-loop-paired-command-visits-20261010/parameters.json.gz`: count_widths[1]=64
- `proto-bpf-loop-paired-command-visits-20261010/parameters.json.gz`: count_widths[2]=64
- `proto-bpf-loop-paired-command-visits-20261010/results.json.gz`: verification.p31_guard_inline.statistics[0].total_states=12840
- `proto-bpf-loop-paired-command-visits-20261010/results.json.gz`: verification.p32_guard_inline.statistics[0].total_states=13135
- `proto-bpf-loop-paired-command-visits-20261010/results.json.gz`: verification.p33_guard_inline.statistics[0].total_states=13135

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 193 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-bpf-loop-paired-command-visits-20261010.001.csv](proto-bpf-loop-paired-command-visits-20261010.001.csv).
