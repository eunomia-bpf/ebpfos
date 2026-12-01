# v-container-20261012.tar.gz

Recorded 2026-10-10 from `results/v-container-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTAINER-ARGUMENTS-20261012.md](../../../experiments/v-verifier/CONTAINER-ARGUMENTS-20261012.md):

> Raw evidence: `results/v-container-20261012/`, with final runs in `differential-final/` and `negative-*/`, exact source checks in `host-and-source.tar.gz`, and key CSV. LLVM 18.1.3; L1 image SHA256 `a32886856955a2eb453fc6f70f33399e9cd8da7dd4eeaafcabffc4183b3a14f6`, native image `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`. The patch is pushed as kernel `f014c2159`; the executed L1 build uses kernel base `4de928bd5` plus this patch; later native registration commits were not in that executed image. Failed kernel-member, incomplete compiler snapshot, native-IR userspace link, missing GPL and wrong verifier-entry attempts are retained as diagnostics, with no execution claims.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-container-20261012/differential-syscall/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-container-20261012/differential-syscall/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-container-20261012/differential-final/native-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3525086 (timeout)
- `v-container-20261012/differential-final/stock-verifier.log.gz`: processed 37 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `v-container-20261012/differential-final/bpf-kvm.log.gz`: ADMITTED btf=13 functions=2 globals=2 instructions=28
- `v-container-20261012/negative-context_receiver/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-container-20261012/negative-context_receiver/bpf-kvm.log.gz`: libbpf: failed to load object '/program.o'
- `v-container-20261012/negative-context_receiver/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3530350 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 81 regular files and read 81 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-container-20261012.tar.gz.001.csv](v-container-20261012.tar.gz.001.csv).
