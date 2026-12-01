# rt-native-entry-20261014-02

Recorded 2026-10-10 from `results/rt-native-entry-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt native entry 20261014 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-native-entry-20261014-02/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-02/source-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-02/source-ir.log.gz`: !4 = distinct !DICompileUnit(language: DW_LANG_C11, file: !5, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-native-entry-20261014-02/controller.log.gz`: RuntimeError: types: LLVM ERROR: ambiguous source BTF name: inode
- `rt-native-entry-20261014-02/source-ir.log.gz`: !465 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !466}
- `rt-native-entry-20261014-02/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-native-entry-20261014-02/runtime-compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-native-entry-20261014-02/source-ir.log.gz`: !40706 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !38062, file: !17104, line: 100, baseType: !40707, size: 64, offset: 128)
- `rt-native-entry-20261014-02/types.log.gz`: LLVM ERROR: ambiguous source BTF name: inode
- `rt-native-entry-20261014-02/failure.log.gz`: RuntimeError: types: LLVM ERROR: ambiguous source BTF name: inode

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 83 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-native-entry-20261014-02.001.csv](rt-native-entry-20261014-02.001.csv).
