# rt-native-entry-20261014-06

Recorded 2026-10-10 from `results/rt-native-entry-20261014-06`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt native entry 20261014 06. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-native-entry-20261014-06/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1128, globals: !1689, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-06/source-ir.log.gz`: !7997 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7998, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7999, retainedTypes: !8302, globals: !1689, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-06/source-ir.log.gz`: !12482 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12483, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !12484, retainedTypes: !13111, globals: !1689, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-native-entry-20261014-06/controller.log.gz`: RuntimeError: physical1: incompatible logical source prototype: inode_just_drop physical=0 discarded=0 registers=1 complete=1 source=0
- `rt-native-entry-20261014-06/source-ir.log.gz`: !954 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-native-entry-20261014-06/provider1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-20261014-06/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-20261014-06/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-20261014-06/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-20261014-06/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-20261014-06/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-native-entry-20261014-06/work/compiler/wi
- `rt-native-entry-20261014-06/provider1-types.log.gz`: {"call_parameters":4,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":4,"prototypes":0,"read_chain_loads":4,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-native-entry-20261014-06/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-native-entry-20261014-06/work/writes.tsv`: numeric.count.min=1.0
- `rt-native-entry-20261014-06/work/writes.tsv`: numeric.count.max=1.0
- `rt-native-entry-20261014-06/work/writes.tsv`: numeric.count.sum=1.0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 129 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-native-entry-20261014-06.001.csv](rt-native-entry-20261014-06.001.csv).
