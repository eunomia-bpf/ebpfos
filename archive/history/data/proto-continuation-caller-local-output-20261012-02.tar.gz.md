# proto-continuation-caller-local-output-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-caller-local-output-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto continuation caller local output 20261012 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-continuation-caller-local-output-20261012-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-continuation-caller-local-output-20261012-02/source-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-caller-local-output-20261012-02/source-ir.log.gz`: !13 = distinct !DICompileUnit(language: DW_LANG_C11, file: !14, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15, retainedTypes: !157, globals: !3938, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-caller-local-output-20261012-02/reader-build.log.gz`: /workspaces/repository/results/proto-continuation-caller-local-output-20261012-02/work/sources/continuation-caller-local-output/fixture.h:9:110: error: must use 'struct' tag to refer to type 'Output'
- `proto-continuation-caller-local-output-20261012-02/source-ir.log.gz`: !3219 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3212, file: !30, line: 100, baseType: !3220, size: 64, offset: 128)
- `proto-continuation-caller-local-output-20261012-02/reader-build.log.gz`: 1 error generated.
- `proto-continuation-caller-local-output-20261012-02/source-ir.log.gz`: !945 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !942, file: !846, line: 625, baseType: !158, size: 64, offset: 128)
- `proto-continuation-caller-local-output-20261012-02/failure.log.gz`: RuntimeError: reader-build: In file included from /workspaces/repository/results/proto-continuation-caller-local-output-20261012-02/work/sources/continuation-caller-local-output/reader.bpf.c:2:
- `proto-continuation-caller-local-output-20261012-02/failure.log.gz`: /workspaces/repository/results/proto-continuation-caller-local-output-20261012-02/work/sources/continuation-caller-local-output/fixture.h:9:110: error: must use 'struct' tag to refer to type 'Output'
- `proto-continuation-caller-local-output-20261012-02/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-caller-local-output-20261012-02.tar.gz.001.csv](proto-continuation-caller-local-output-20261012-02.tar.gz.001.csv).
