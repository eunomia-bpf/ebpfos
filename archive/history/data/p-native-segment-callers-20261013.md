# p-native-segment-callers-20261013

Recorded 2026-10-10 from `results/p-native-segment-callers-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native segment callers 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-segment-callers-20261013/retained-dis.log.gz`: !53 = distinct !DICompileUnit(language: DW_LANG_C11, file: !54, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !55, retainedTypes: !1018, globals: !7754, splitDebugInlining: false, nameTableKind: None)
- `p-native-segment-callers-20261013/retained-dis.log.gz`: !7805 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-segment-callers-20261013/baseline-dis.log.gz`: !53 = distinct !DICompileUnit(language: DW_LANG_C11, file: !54, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !55, retainedTypes: !1018, globals: !7754, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-segment-callers-20261013/after-0-assembly-requirements.log.gz`: error: unlowered x86 assembly: opcode=MOV64rd; effect instruction requires its lowering: MOV64rd in __show_regs
- `p-native-segment-callers-20261013/after-3-assembly-requirements.log.gz`: error: unlowered x86 assembly: opcode=MOV32sr; exception recovery required at offset 0: type/data 2065, fixup section .text offset 0 in __switch_to
- `p-native-segment-callers-20261013/after-2-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":5,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-segment-callers-20261013/after-3-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":19,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"indexed_object_arguments":0,"integer_pointer_values":3,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":23,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-segment-callers-20261013/after-3-types.log.gz`: pointer_result_abi __switch_to
- `p-native-segment-callers-20261013/after-2-assembly-requirements.log.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in start_thread
- `p-native-segment-callers-20261013/after-1-assembly-requirements.log.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in x86_fsbase_read_task at line 2148048633
- `p-native-segment-callers-20261013/before-2-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":5,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 102 regular files and read 94 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-segment-callers-20261013.001.csv](p-native-segment-callers-20261013.001.csv).
