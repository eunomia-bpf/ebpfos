# u-atomic-retry-20261011

Recorded 2026-10-10 from `results/u-atomic-retry-20261011`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u atomic retry 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `u-atomic-retry-20261011/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `u-atomic-retry-20261011/1-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `u-atomic-retry-20261011/2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-atomic-retry-20261011/3-ir.log.gz`: !1560 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1331, file: !1284, line: 100, baseType: !1561, size: 64, offset: 128)
- `u-atomic-retry-20261011/3-ir.log.gz`: !4724 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !4711, file: !2908, line: 1318, baseType: !538, size: 8, offset: 392)
- `u-atomic-retry-20261011/3-ir.log.gz`: !478 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !475, file: !395, line: 625, baseType: !118, size: 64, offset: 128)
- `u-atomic-retry-20261011/3-ir.log.gz`: !3272 = !DIDerivedType(tag: DW_TAG_member, name: "tailcall_bypass", scope: !3269, file: !2908, line: 1797, baseType: !332, size: 64, offset: 64)
- `u-atomic-retry-20261011/2-ir.log.gz`: !4724 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !4711, file: !2908, line: 1318, baseType: !538, size: 8, offset: 392)
- `u-atomic-retry-20261011/2-ir.log.gz`: !4741 = !DIDerivedType(tag: DW_TAG_member, name: "verified", scope: !4736, file: !2908, line: 1787, baseType: !538, size: 1, offset: 25, flags: DIFlagBitField, extraData: i64 24)
- `u-atomic-retry-20261011/0-ir.log.gz`: !240 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !237, file: !141, line: 625, baseType: !148, size: 64, offset: 128)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 80 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-atomic-retry-20261011.001.csv](u-atomic-retry-20261011.001.csv).
