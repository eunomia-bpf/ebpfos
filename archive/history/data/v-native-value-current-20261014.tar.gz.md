# v-native-value-current-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-value-current-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-VALUE-CURRENT-20261014.md](../../../experiments/v-verifier/NATIVE-VALUE-CURRENT-20261014.md):

> Key CSV. Handoff: `.build/v-native-value-current-20261014/image-complete`, image `ac5d7d2dde96`, checker `215e4ffe8`, definition. All 1,563 entries register; valid/invalid load controls return 0/−22. No kernel, budget or KOperation change.

Recorded command/input/tool observations:

- `v-native-value-current-20261014/controls/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `v-native-value-current-20261014/image-complete-build/linux-final-link.log.gz`: removed VAR 23837 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=338552 size=24 source_size=24 matches=0
- `v-native-value-current-20261014/image-complete-build/linux-final-link.log.gz`: removed VAR 23839 __TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=338576 size=24 source_size=24 matches=0
- `v-native-value-current-20261014/differential/execution-native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1688992 (timeout)
- `v-native-value-current-20261014/differential/types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `v-native-value-current-20261014/image-build/linux-final-link.log.gz`: removed VAR 24504 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549528 size=8 source_size=8 matches=0
- `v-native-value-current-20261014/image-build/linux-final-link.log.gz`: kept 60678 types; removed 583 invalid allocation descriptions
- `v-native-value-current-20261014/image-build/linux-final-link.log.gz`: Failed to generate BTF for vmlinux

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 120 regular files and read 95 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-value-current-20261014.tar.gz.001.csv](v-native-value-current-20261014.tar.gz.001.csv), [v-native-value-current-20261014.tar.gz.002.csv](v-native-value-current-20261014.tar.gz.002.csv), [v-native-value-current-20261014.tar.gz.003.csv](v-native-value-current-20261014.tar.gz.003.csv), [v-native-value-current-20261014.tar.gz.004.csv](v-native-value-current-20261014.tar.gz.004.csv), [v-native-value-current-20261014.tar.gz.005.csv](v-native-value-current-20261014.tar.gz.005.csv).
