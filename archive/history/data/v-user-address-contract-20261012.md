# v-user-address-contract-20261012

Recorded 2026-10-10 from `results/v-user-address-contract-20261012`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v user address contract 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-user-address-contract-20261012/negative-kernel/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-user-address-contract-20261012/negative-kernel/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-user-address-contract-20261012/differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=3 instructions=447
- `v-user-address-contract-20261012/differential/stock-verifier.log`: processed 1659 insns (limit 1000000) max_states_per_insn 5 total_states 56 peak_states 47 mark_read 0
- `v-user-address-contract-20261012/negative-read/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-user-address-contract-20261012/negative-read/stock-verifier.log`: R1 invalid mem access 'scalar'
- `v-user-address-contract-20261012/negative-read/stock-verifier.log`: processed 1656 insns (limit 1000000) max_states_per_insn 5 total_states 56 peak_states 47 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41 regular files and read 42 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-user-address-contract-20261012.001.csv](v-user-address-contract-20261012.001.csv).
