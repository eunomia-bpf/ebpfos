# v-abi-shapes-20261011

Recorded 2026-10-10 from `results/v-abi-shapes-20261011`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v abi shapes 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-abi-shapes-20261011/host/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !13, splitDebugInlining: false, nameTableKind: None)
- `v-abi-shapes-20261011/host/ir.log`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-abi-shapes-20261011/host/pointer-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !25, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-abi-shapes-20261011/host/width-link.log`: component unit ABI mismatch: shared
- `v-abi-shapes-20261011/host/baseline.log`: error: <unknown>:0:0: in function seven i64 (i64, i32, i64, i32, i8, i16, i64): stack arguments are not supported
- `v-abi-shapes-20261011/host/ir.log`: !34 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !28, file: !6, line: 4, baseType: !5, size: 64, offset: 320)
- `v-abi-shapes-20261011/host/ir.log`: !93 = distinct !DISubprogram(name: "seven_pointer_result", scope: !6, file: !6, line: 607, type: !94, scopeLine: 608, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !96)
- `v-abi-shapes-20261011/host-public/pointer-baseline.log`: error: tools/componentizer/idioms/fixtures/scalar_arg_pointer_tail.c:254:17: in function __v_scalar_driver i32 (ptr): 0x60493ac39650: i64 = GlobalAddress<ptr @nine> 0, tools/componentizer/idioms/fixtures/scalar_arg_pointer_tail.c:254:17 too many arguments
- `v-abi-shapes-20261011/host-public/pointer-twice-ir.log`: !66 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !60, file: !6, line: 142, baseType: !5, size: 64, offset: 320)
- `v-abi-shapes-20261011/host-public/empty-twice-ir.log`: !51 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !45, file: !7, line: 4, baseType: !14, size: 64, offset: 320)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 282 regular files and read 68 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-abi-shapes-20261011.001.csv](v-abi-shapes-20261011.001.csv).
