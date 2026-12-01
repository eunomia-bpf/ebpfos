# proto-bpf-loop-changing-direction-20261010

Recorded 2026-10-10 from `results/proto-bpf-loop-changing-direction-20261010`. Run date 2026-10-10 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto bpf loop changing direction 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-bpf-loop-changing-direction-20261010/checks.txt.gz`: libbpf: prog 'branch_guard_inline_entry': BPF program load failed: -E2BIG
- `proto-bpf-loop-changing-direction-20261010/checks.txt.gz`: libbpf: prog 'branch_guard_inline_entry': failed to load: -E2BIG
- `proto-bpf-loop-changing-direction-20261010/parameters.json.gz`: counts[0]=0
- `proto-bpf-loop-changing-direction-20261010/parameters.json.gz`: counts[1]=112
- `proto-bpf-loop-changing-direction-20261010/results.json.gz`: record.admitted=1
- `proto-bpf-loop-changing-direction-20261010/results.json.gz`: verification.branch_guard_inline.statistics[0].total_states=32349
- `proto-bpf-loop-changing-direction-20261010/results.json.gz`: verification.arith_guard_inline.statistics[0].total_states=2411

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](proto-bpf-loop-changing-direction-20261010.001.csv) records untimed native/BPF controls for counted circular traversals whose direction changes on each visit, using branch and arithmetic updates with forward, backward, alternating and random patterns. The branch form exhausts the recorded stock instruction-processing budget and is not admitted. The arithmetic form admits and its recorded BPF/native batches match. Both source forms retain their native observations, while the rejected branch form has no BPF execution. This is a fixture representation result, with no Linux-function or whole-kernel admission credit and no general traversal proof.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [proto-bpf-loop-changing-direction-20261010.001.csv](proto-bpf-loop-changing-direction-20261010.001.csv).
