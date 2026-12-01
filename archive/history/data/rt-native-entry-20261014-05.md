# rt-native-entry-20261014-05

Recorded 2026-10-10 from `results/rt-native-entry-20261014-05`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt native entry 20261014 05. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-native-entry-20261014-05/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1128, globals: !1689, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-05/source-ir.log.gz`: !7997 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7998, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7999, retainedTypes: !8302, globals: !1689, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-05/source-ir.log.gz`: !12482 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12483, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !12484, retainedTypes: !13111, globals: !1689, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-native-entry-20261014-05/controller.log.gz`: RuntimeError: types: LLVM ERROR: closure has an external implementation
- `rt-native-entry-20261014-05/source-ir.log.gz`: !954 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-native-entry-20261014-05/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-native-entry-20261014-05/source-selection.json.gz`: reason=same configured original bodies and layouts as execution image; canonical file differs by CONFIG_EPOLL
- `rt-native-entry-20261014-05/source-ir.log.gz`: !19120 = distinct !DICompositeType(tag: DW_TAG_structure_type, name: "fs_parse_result", file: !19110, line: 54, size: 128, elements: !19121)
- `rt-native-entry-20261014-05/types.log.gz`: LLVM ERROR: closure has an external implementation
- `rt-native-entry-20261014-05/failure.log.gz`: RuntimeError: types: LLVM ERROR: closure has an external implementation

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 85 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-native-entry-20261014-05.001.csv](rt-native-entry-20261014-05.001.csv).
