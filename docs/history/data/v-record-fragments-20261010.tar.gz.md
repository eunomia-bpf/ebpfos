# v-record-fragments-20261010.tar.gz

Recorded 2026-10-10 from `results/v-record-fragments-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v record fragments 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-record-fragments-20261010/host-integer/after.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)
- `v-record-fragments-20261010/host-integer/after.log`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-record-fragments-20261010/host-integer/before.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-record-fragments-20261010/9101-before-llc.log`: error: kernel-src/kernel/bpf/liveness.c:780:1: in function __arg_track_join { i64, i16 } (i64, i16, i64, i16): aggregate returns are not supported
- `v-record-fragments-20261010/9101-before-llc.log`: error: whole-image-load-test:1:0: in function __wk_load_test i32 (ptr): only small returns supported
- `v-record-fragments-20261010/9101-before-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":3,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":7,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-fragments-20261010/host-value/summary.json`: typed_linker_refuses_erased_record_mismatch=true
- `v-record-fragments-20261010/parameter-controls/9101-valid.log`: INTEGER_RESULT_ABI __arg_track_join bytes=16
- `v-record-fragments-20261010/parameter-controls/9110-valid.log`: INTEGER_RESULT_ABI arg_merge_offsets bytes=16

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 698 regular files and read 315 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-record-fragments-20261010.tar.gz.001.csv](v-record-fragments-20261010.tar.gz.001.csv).
