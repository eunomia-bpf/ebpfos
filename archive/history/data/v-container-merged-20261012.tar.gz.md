# v-container-merged-20261012.tar.gz

Recorded 2026-10-10 from `results/v-container-merged-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/CONTAINER-IMAGE-20261012.md](../../../experiments/v-verifier/CONTAINER-IMAGE-20261012.md):

> Raw: `results/v-container-merged-20261012/`, including separate native/BPF serial, actual rejection logs, build/host diagnostics and source identities. Every positive equality flag is one; neither rejected BPF program executes. The prior tested image remains in place with `.a32886856955` suffixes. Only this owned build was rebuilt; canonical IR/BTF/images remain in place. No full-image admission round was launched.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-container-merged-20261012/wrong-offset-runner.log.gz`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-container-merged-20261012/wrong-offset/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-container-merged-20261012/differential/native-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3580129 (timeout)
- `v-container-merged-20261012/differential/stock-verifier.log.gz`: processed 37 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `v-container-merged-20261012/wrong-parent/bpf-kvm.log.gz`: libbpf: failed to load object '/program.o'
- `v-container-merged-20261012/wrong-parent-runner.log.gz`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-container-merged-20261012/identity.json.gz`: btf_layouts.task_struct.members.stack_refcount=2088

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-container-merged-20261012.tar.gz.001.csv](v-container-merged-20261012.tar.gz.001.csv).
