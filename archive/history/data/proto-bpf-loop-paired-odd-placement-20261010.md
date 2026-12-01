# proto-bpf-loop-paired-odd-placement-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-paired-odd-placement-20261010`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

This completed KVM fixture compares an odd initial visit with an odd final visit around a two-visit countdown loop, using captured wide counts and guarded bounds 31/32/33. All recorded loads admit and the admitted native/BPF outputs match the independent bounded oracle. Moving the odd visit first raises processed verifier work in these compiled forms; emitted branch, register and address details also change, so this does not isolate a single pruning cause. The CSV preserves parameters, stock statistics, code/stack observations and oracle scope. It supplies no Linux work cap, full-image gain or general transformation proof.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-paired-odd-placement-20261010/parameters.json.gz`: count_widths[0]=64
- `proto-bpf-loop-paired-odd-placement-20261010/parameters.json.gz`: count_widths[1]=64
- `proto-bpf-loop-paired-odd-placement-20261010/parameters.json.gz`: count_widths[2]=64
- `proto-bpf-loop-paired-odd-placement-20261010/results.json.gz`: verification.f31_guard_inline.statistics[0].total_states=17185
- `proto-bpf-loop-paired-odd-placement-20261010/results.json.gz`: verification.f32_guard_inline.statistics[0].total_states=20675
- `proto-bpf-loop-paired-odd-placement-20261010/results.json.gz`: verification.f33_guard_inline.statistics[0].total_states=20675

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 211 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-bpf-loop-paired-odd-placement-20261010.001.csv](proto-bpf-loop-paired-odd-placement-20261010.001.csv).
