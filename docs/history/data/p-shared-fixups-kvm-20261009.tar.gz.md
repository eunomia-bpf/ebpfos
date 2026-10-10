# p-shared-fixups-kvm-20261009.tar.gz

Recorded 2026-10-10 from `results/p-shared-fixups-kvm-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 102,400 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p shared fixups kvm 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-shared-fixups-kvm-20261009/assembly-report.json`: functions[0].abi_failure=
- `p-shared-fixups-kvm-20261009/assembly-report.json`: functions[0].decode_failure=
- `p-shared-fixups-kvm-20261009/admission-verifier.log`: processed 5859 insns (limit 1000000) max_states_per_insn 20 total_states 164 peak_states 56 mark_read 0
- `p-shared-fixups-kvm-20261009/bpf-verifier.log`: processed 5859 insns (limit 1000000) max_states_per_insn 20 total_states 164 peak_states 56 mark_read 0
- `p-shared-fixups-kvm-20261009/initial-native-boot-failure.log`: Kernel panic - not syncing: IO-APIC + timer doesn't work!  Boot with apic=debug and send a report.  Then try booting with the 'noapic' option.
- `p-shared-fixups-kvm-20261009/summary.json`: initial_native_boot_failure=IO-APIC timer panic before oracle; retry succeeded; initial-native-boot-failure.log

The extract contains 254 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-shared-fixups-kvm-20261009.tar.gz.001.csv](p-shared-fixups-kvm-20261009.tar.gz.001.csv).
