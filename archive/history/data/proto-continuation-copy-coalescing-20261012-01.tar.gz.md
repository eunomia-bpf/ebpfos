# proto-continuation-copy-coalescing-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-copy-coalescing-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-copy-coalescing/README.md](../../../experiments/proto/archive/loops/continuation-copy-coalescing/README.md):

> Analysis, measurements, transfers,
> layout, interference, comparisons,
> native controls, examples and attempt.
> Compressed raw: `results/proto-continuation-copy-coalescing-20261012-01/`.

Recorded command/input/tool observations:

- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: !46 = distinct !DICompileUnit(language: DW_LANG_C11, file: !47, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !48, retainedTypes: !189, globals: !3963, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: !3969 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3970, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3971, retainedTypes: !4236, globals: !7627, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: !3244 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3237, file: !62, line: 100, baseType: !3245, size: 64, offset: 128)
- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: !4126 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-copy-coalescing-20261012-01/ir-316.log.gz`: !974 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !971, file: !875, line: 625, baseType: !190, size: 64, offset: 128)
- `proto-continuation-copy-coalescing-20261012-01/native/kernel.log.gz`: [    2.283276] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-continuation-copy-coalescing-20261012-01/native/kernel.log.gz`: [    2.321425] busybox (71) used greatest stack depth: 13840 bytes left
- `proto-continuation-copy-coalescing-20261012-01/native/kernel.log.gz`: [    2.410227] control (74) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 92 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-copy-coalescing-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-copy-coalescing-20261012-01.tar.gz.001.csv](proto-continuation-copy-coalescing-20261012-01.tar.gz.001.csv), [proto-continuation-copy-coalescing-20261012-01.tar.gz.002.csv](proto-continuation-copy-coalescing-20261012-01.tar.gz.002.csv), [proto-continuation-copy-coalescing-20261012-01.tar.gz.003.csv](proto-continuation-copy-coalescing-20261012-01.tar.gz.003.csv), [proto-continuation-copy-coalescing-20261012-01.tar.gz.004.csv](proto-continuation-copy-coalescing-20261012-01.tar.gz.004.csv).
