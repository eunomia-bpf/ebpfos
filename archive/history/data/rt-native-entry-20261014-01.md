# rt-native-entry-20261014-01

Recorded 2026-10-10 from `results/rt-native-entry-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt native entry 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-native-entry-20261014-01/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-01/source-ir.log.gz`: !7547 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7548, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7549, retainedTypes: !7994, globals: !15533, splitDebugInlining: false, nameTableKind: None)
- `rt-native-entry-20261014-01/source-ir.log.gz`: !15538 = distinct !DICompileUnit(language: DW_LANG_C11, file: !15539, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15540, retainedTypes: !23426, globals: !23861, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-native-entry-20261014-01/controller.log.gz`: RuntimeError: types: LLVM ERROR: unresolved file assembly in closure
- `rt-native-entry-20261014-01/source-ir.log.gz`: module asm ".lto_discard __probestub_x86_fpu_after_save, __probestub_x86_fpu_before_save, __probestub_x86_fpu_copy_dst, __probestub_x86_fpu_dropped, __probestub_x86_fpu_regs_activated, __probestub_x86_fpu_regs_deactivated, __probestub_x86_fpu_xstate_check_failed, __traceiter_x86_fpu_after_save, __traceiter_x86_fpu_before_save, __traceiter_x86_fpu_copy_dst, __traceiter_x86_fpu_dropped, __traceiter_x86_fpu_regs_activated, __traceiter_x86_fpu_regs_deactivated, __traceiter_x86_fpu_xstate_check_failed, __tracepoint_x86_fpu_after_save, __tracepoint_x86_fpu_before_save, __tracepoint_x86_fpu_copy_dst, __tracepoint_x86_fpu_dropped, __tracepo
- `rt-native-entry-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-native-entry-20261014-01/runtime-compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-native-entry-20261014-01/source-ir.log.gz`: !422052 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !422049, file: !1588, line: 625, baseType: !84, size: 64, offset: 128)
- `rt-native-entry-20261014-01/types.log.gz`: LLVM ERROR: unresolved file assembly in closure
- `rt-native-entry-20261014-01/failure.log.gz`: RuntimeError: types: LLVM ERROR: unresolved file assembly in closure

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 81 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-native-entry-20261014-01.001.csv](rt-native-entry-20261014-01.001.csv).
