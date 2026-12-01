# v-native-nonnull-contracts-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-nonnull-contracts-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-NONNULL-CONTRACTS-20261014.md](../../../experiments/v-verifier/NATIVE-NONNULL-CONTRACTS-20261014.md):

> Raw: `results/v-native-nonnull-contracts-20261014/`. `final/` contains 138 paired KVM loads of all 69 terminal units from WK 181433, on its exact `fd75117ab8d1` image, four CPUs/4,096 MiB, unchanged budgets and field table. Both compilers use committed `af5131125`, differing only in this rule. **17 objects change; own/full admissions remain 0→0**. Every original body passes LLVM differential comparison. This terminal-unit scope omits WK's linked support: seven changed loads stop on unresolved support, not new P regressions. Eight need typed callers. Two reach later body failures: `generic_fillattr` rejects arithmetic on nullable `inode->i_sb`; `mm_release` rejects its zero-extent futex buffer. The other 52 objects remain identical. WK containing acceptance is pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-nonnull-contracts-20261014/differential/missing-component-flag/bpf-execution.txt.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `v-native-nonnull-contracts-20261014/differential/missing-component-flag/bpf-execution.txt.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `v-native-nonnull-contracts-20261014/differential/native-nonnull-bpf-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2388682 (timeout)
- `v-native-nonnull-contracts-20261014/control-initial/baseline-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `v-native-nonnull-contracts-20261014/control/candidate-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":1,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `v-native-nonnull-contracts-20261014/control/baseline-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 161 regular files and read 138 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-nonnull-contracts-20261014.tar.gz.001.csv](v-native-nonnull-contracts-20261014.tar.gz.001.csv), [v-native-nonnull-contracts-20261014.tar.gz.002.csv](v-native-nonnull-contracts-20261014.tar.gz.002.csv), [v-native-nonnull-contracts-20261014.tar.gz.003.csv](v-native-nonnull-contracts-20261014.tar.gz.003.csv), [v-native-nonnull-contracts-20261014.tar.gz.004.csv](v-native-nonnull-contracts-20261014.tar.gz.004.csv), [v-native-nonnull-contracts-20261014.tar.gz.005.csv](v-native-nonnull-contracts-20261014.tar.gz.005.csv), [v-native-nonnull-contracts-20261014.tar.gz.006.csv](v-native-nonnull-contracts-20261014.tar.gz.006.csv), [v-native-nonnull-contracts-20261014.tar.gz.007.csv](v-native-nonnull-contracts-20261014.tar.gz.007.csv), [v-native-nonnull-contracts-20261014.tar.gz.008.csv](v-native-nonnull-contracts-20261014.tar.gz.008.csv), [v-native-nonnull-contracts-20261014.tar.gz.009.csv](v-native-nonnull-contracts-20261014.tar.gz.009.csv), [v-native-nonnull-contracts-20261014.tar.gz.010.csv](v-native-nonnull-contracts-20261014.tar.gz.010.csv), [v-native-nonnull-contracts-20261014.tar.gz.011.csv](v-native-nonnull-contracts-20261014.tar.gz.011.csv), [v-native-nonnull-contracts-20261014.tar.gz.012.csv](v-native-nonnull-contracts-20261014.tar.gz.012.csv).
