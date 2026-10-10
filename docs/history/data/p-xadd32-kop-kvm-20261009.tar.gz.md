# p-xadd32-kop-kvm-20261009.tar.gz

Recorded 2026-10-10 from `results/p-xadd32-kop-kvm-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 180,224 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p xadd32 kop kvm 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-xadd32-kop-kvm-20261009/admission-misaligned32-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-xadd32-kop-kvm-20261009/admission-misaligned32-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `p-xadd32-kop-kvm-20261009/admission-misaligned32-execution.log`: libbpf: failed to load object '/closure.o'
- `p-xadd32-kop-kvm-20261009/admission-misaligned64-verifier.log`: processed 5 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `p-xadd32-kop-kvm-20261009/admission-verifier.log`: processed 818 insns (limit 1000000) max_states_per_insn 3 total_states 52 peak_states 52 mark_read 0
- `p-xadd32-kop-kvm-20261009/bpf-verifier.log`: processed 818 insns (limit 1000000) max_states_per_insn 3 total_states 52 peak_states 52 mark_read 0

The extract contains 260 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 40 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-xadd32-kop-kvm-20261009.tar.gz.001.csv](p-xadd32-kop-kvm-20261009.tar.gz.001.csv).
