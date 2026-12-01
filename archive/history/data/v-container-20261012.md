# v-container-20261012

Recorded 2026-10-10 from `results/v-container-20261012`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v container 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-container-20261012/differential-syscall/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-container-20261012/differential-syscall/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-container-20261012/differential-syscall/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-container-20261012/differential-ready/native-runner.log`: clang-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `v-container-20261012/differential-licensed/bpf-kvm.log`: ADMITTED btf=13 functions=2 globals=2 instructions=28
- `v-container-20261012/differential-licensed/stock-verifier.log`: processed 37 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 26 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-container-20261012.001.csv](v-container-20261012.001.csv).
