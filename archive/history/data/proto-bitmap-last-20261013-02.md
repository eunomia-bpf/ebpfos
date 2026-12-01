# proto-bitmap-last-20261013-02

Recorded 2026-10-10 from `results/proto-bitmap-last-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto bitmap last 20261013 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-bitmap-last-20261013-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-bitmap-last-20261013-02/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !145, globals: !3928, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-last-20261013-02/source-ir.log.gz`: !3934 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3935, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3936, retainedTypes: !4201, globals: !7592, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-bitmap-last-20261013-02/source-ir.log.gz`: !3209 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3202, file: !17, line: 100, baseType: !3210, size: 64, offset: 128)
- `proto-bitmap-last-20261013-02/source-ir.log.gz`: !4091 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-bitmap-last-20261013-02/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-bitmap-last-20261013-02/work/sources/bitmap-last-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-bitmap-last-20261013-02/work/reader.bc"], "rc": 0}
- `proto-bitmap-last-20261013-02/source-ir.log.gz`: !935 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !932, file: !836, line: 625, baseType: !147, size: 64, offset: 128)
- `proto-bitmap-last-20261013-02/shape-build.log.gz`: /workspaces/repository/results/proto-bitmap-last-20261013-02/work/sources/bitmap-last-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-bitmap-last-20261013-02/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/bitmap-last-verified-steps/run.py", line 31, in main
- `proto-bitmap-last-20261013-02/failure.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/results/wk-20261012T163930Z/compiler/assembly.so.gz'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-bitmap-last-20261013-02.001.csv](proto-bitmap-last-20261013-02.001.csv).
