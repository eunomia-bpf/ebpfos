# proto-bpf-loop-count-width-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-count-width-20261010`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto bpf loop count width 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-count-width-20261010/checks.txt.gz`: libbpf: prog 'n31_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-count-width-20261010/checks.txt.gz`: libbpf: prog 'n31_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-count-width-20261010/parameters.json.gz`: count_widths[0]=32
- `proto-bpf-loop-count-width-20261010/parameters.json.gz`: count_widths[1]=32
- `proto-bpf-loop-count-width-20261010/parameters.json.gz`: count_widths[2]=32
- `proto-bpf-loop-count-width-20261010/results.json.gz`: verification.w31_guard_inline.statistics[0].total_states=30512
- `proto-bpf-loop-count-width-20261010/results.json.gz`: verification.w32_guard_inline.statistics[0].total_states=29518
- `proto-bpf-loop-count-width-20261010/results.json.gz`: verification.w33_guard_inline.statistics[0].total_states=31881

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The KVM fixture pairs narrow and wide captured counts for the same guarded branching walk. The [CSV](proto-bpf-loop-count-width-20261010.001.csv) retains stock verdicts, verifier work, fixture parameters and admitted/native checks. Wide-count bounds 31 and 32 admit and match the fixture oracle; the narrow variants and wide bound 33 hit the unchanged instruction limit. Widening changes the optimized guard and register facts as well as source width. This is a recorded fixture result, without a general Linux work cap, timing result or whole-kernel admission gain.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 140 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-count-width-20261010.001.csv](proto-bpf-loop-count-width-20261010.001.csv).
