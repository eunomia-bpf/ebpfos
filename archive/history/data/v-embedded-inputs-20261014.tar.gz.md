# v-embedded-inputs-20261014.tar.gz

Recorded 2026-10-10 from `results/v-embedded-inputs-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/EMBEDDED-INPUTS-20261014.md](../../../experiments/v-verifier/EMBEDDED-INPUTS-20261014.md):

> Key CSV records all 118 pairs, failed/final
> execution counts and actual tool/image/library identities. Raw:
> `results/v-embedded-inputs-20261014/` (compressed KVM records, observer outputs,
> commands and `checks.tar.gz`). No whole-image run or canonical input copy.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-embedded-inputs-20261014/differential/bpf-execution.txt.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `v-embedded-inputs-20261014/differential/bpf-execution.txt.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `v-embedded-inputs-20261014/differential/bpf-execution.txt.gz`: libbpf: failed to load object '/program.o'
- `v-embedded-inputs-20261014/differential-bound-rows/bpf-execution.txt.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `v-embedded-inputs-20261014/differential-bound-rows/bpf-execution.txt.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `v-embedded-inputs-20261014/differential-bound-rows/bpf-execution.txt.gz`: libbpf: failed to load object '/program.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 81 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-embedded-inputs-20261014.tar.gz.001.csv](v-embedded-inputs-20261014.tar.gz.001.csv), [v-embedded-inputs-20261014.tar.gz.002.csv](v-embedded-inputs-20261014.tar.gz.002.csv), [v-embedded-inputs-20261014.tar.gz.003.csv](v-embedded-inputs-20261014.tar.gz.003.csv), [v-embedded-inputs-20261014.tar.gz.004.csv](v-embedded-inputs-20261014.tar.gz.004.csv), [v-embedded-inputs-20261014.tar.gz.005.csv](v-embedded-inputs-20261014.tar.gz.005.csv), [v-embedded-inputs-20261014.tar.gz.006.csv](v-embedded-inputs-20261014.tar.gz.006.csv), [v-embedded-inputs-20261014.tar.gz.007.csv](v-embedded-inputs-20261014.tar.gz.007.csv), [v-embedded-inputs-20261014.tar.gz.008.csv](v-embedded-inputs-20261014.tar.gz.008.csv), [v-embedded-inputs-20261014.tar.gz.009.csv](v-embedded-inputs-20261014.tar.gz.009.csv), [v-embedded-inputs-20261014.tar.gz.010.csv](v-embedded-inputs-20261014.tar.gz.010.csv), [v-embedded-inputs-20261014.tar.gz.011.csv](v-embedded-inputs-20261014.tar.gz.011.csv), [v-embedded-inputs-20261014.tar.gz.012.csv](v-embedded-inputs-20261014.tar.gz.012.csv), [v-embedded-inputs-20261014.tar.gz.013.csv](v-embedded-inputs-20261014.tar.gz.013.csv), [v-embedded-inputs-20261014.tar.gz.014.csv](v-embedded-inputs-20261014.tar.gz.014.csv), [v-embedded-inputs-20261014.tar.gz.015.csv](v-embedded-inputs-20261014.tar.gz.015.csv).
