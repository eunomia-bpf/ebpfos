# proto-continuation-scalar-storage-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-scalar-storage-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/continuation-scalar-storage/analysis.md](../../../experiments/proto/continuation-scalar-storage/analysis.md):

> All three raw directories are cited here:
> `results/proto-continuation-scalar-storage-20261012-01/`,
> `results/proto-continuation-scalar-storage-20261012-02/`, and
> `results/proto-continuation-scalar-storage-20261012-03/`.
> They retain compressed sources, commands, LLVM/ELF, native and compiled guest
> logs and source-event streams. Each adjacent CSV is under 1 MB. Private build
> files are compressed, read back and removed only after publication is pushed.

Recorded command/input/tool observations:

- `proto-continuation-scalar-storage-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !13 = distinct !DICompileUnit(language: DW_LANG_C11, file: !14, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15, retainedTypes: !157, globals: !3938, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !3219 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3212, file: !30, line: 100, baseType: !3220, size: 64, offset: 128)
- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !4101 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !945 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !942, file: !846, line: 625, baseType: !158, size: 64, offset: 128)
- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !402381 = !DIDerivedType(tag: DW_TAG_member, name: "verified", scope: !402376, file: !7915, line: 1787, baseType: !747, size: 1, offset: 25, flags: DIFlagBitField, extraData: i64 24)
- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !402812 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !398425, file: !30, line: 100, baseType: !402813, size: 64, offset: 128)
- `proto-continuation-scalar-storage-20261012-01/source-ir.log.gz`: !404580 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !404577, file: !846, line: 625, baseType: !158, size: 64, offset: 128)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-scalar-storage-20261012-01.tar.gz.001.csv](proto-continuation-scalar-storage-20261012-01.tar.gz.001.csv).
