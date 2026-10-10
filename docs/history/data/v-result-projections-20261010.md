# v-result-projections-20261010

Recorded 2026-10-10 from `results/v-result-projections-20261010`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v result projections 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-result-projections-20261010/13461-wk-codegen.log`: error: kernel-src/fs/inode.c:2779:2: in function inode_set_ctime_to_ts { i64, i64 } (ptr, i64, i64): aggregate returns are not supported
- `v-result-projections-20261010/13924-wk-codegen.log`: error: kernel-src/fs/libfs.c:2125:25: in function simple_inode_init_ts void (ptr, ptr): only small returns supported
- `v-result-projections-20261010/13461-wk-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":7,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":3,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-result-projections-20261010/13924-fragments-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":4,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-result-projections-20261010/13924-fragments-types.log`: INTEGER_RESULT_ABI simple_inode_init_ts bytes=16
- `v-result-projections-20261010/13461-fragments-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":7,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":3,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-result-projections-20261010/13461-fragments-types.log`: INTEGER_RESULT_ABI inode_set_ctime_to_ts bytes=16
- `v-result-projections-20261010/13924-fragments-codegen.log`: error: kernel-src/fs/libfs.c:2125:25: in function simple_inode_init_ts void (ptr, ptr): only small returns supported

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 29 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-result-projections-20261010.001.csv](v-result-projections-20261010.001.csv).
