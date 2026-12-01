# proto-timekeeping-hres-20261013-01

Recorded 2026-10-10 from `results/proto-timekeeping-hres-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto timekeeping hres 20261013 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-timekeeping-hres-20261013-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-timekeeping-hres-20261013-01/source-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !402, globals: !4186, splitDebugInlining: false, nameTableKind: None)
- `proto-timekeeping-hres-20261013-01/source-ir.log.gz`: !4248 = distinct !DICompileUnit(language: DW_LANG_C11, file: !4249, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4250, retainedTypes: !4251, globals: !7559, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-timekeeping-hres-20261013-01/source-ir.log.gz`: !3453 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3446, file: !354, line: 100, baseType: !3454, size: 64, offset: 128)
- `proto-timekeeping-hres-20261013-01/source-ir.log.gz`: !6918 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !6911, file: !354, line: 100, baseType: !6919, size: 64, offset: 128)
- `proto-timekeeping-hres-20261013-01/source-ir.log.gz`: !1352 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !1349, file: !835, line: 625, baseType: !99, size: 64, offset: 128)
- `proto-timekeeping-hres-20261013-01/source-ir.log.gz`: !4912 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !4909, file: !835, line: 625, baseType: !99, size: 64, offset: 128)
- `proto-timekeeping-hres-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-timekeeping-hres-20261013-01/work/sources/timekeeping-hres-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-timekeeping-hres-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-timekeeping-hres-20261013-01/work/sources/timekeeping-hres-verified-steps/shape.cpp:15:2: error: 'auto' deduced as 'Function' in declaration of 'source' and deduced as 'GlobalVariable' in declaration of 'tk'
- `proto-timekeeping-hres-20261013-01/failure.log.gz`: 1 warning and 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-timekeeping-hres-20261013-01.001.csv](proto-timekeeping-hres-20261013-01.001.csv).
