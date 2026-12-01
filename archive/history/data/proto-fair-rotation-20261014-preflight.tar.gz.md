# proto-fair-rotation-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-fair-rotation-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/fair-dequeue-outlined-rotation/README.md](../../../experiments/proto/archive/loops/fair-dequeue-outlined-rotation/README.md):

> ```sh
> python3 experiments/proto/archive/loops/fair-dequeue-outlined-rotation/run.py --source results/proto-fair-rotation-20261014-preflight/source.bc.gz --out results/<fresh-run>
> python3 experiments/proto/archive/loops/fair-dequeue-outlined-rotation/extract.py --raw results/<fresh-run>
> ```

Recorded command/input/tool observations:

- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: !35 = distinct !DICompileUnit(language: DW_LANG_C11, file: !36, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !37, retainedTypes: !179, globals: !3958, splitDebugInlining: false, nameTableKind: None)
- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: !3964 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3965, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3966, retainedTypes: !4231, globals: !7622, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: !3239 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3232, file: !51, line: 100, baseType: !3240, size: 64, offset: 128)
- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: !4121 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-fair-rotation-20261014-preflight/ir-1.log.gz`: !967 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !964, file: !868, line: 625, baseType: !181, size: 64, offset: 128)
- `proto-fair-rotation-20261014-preflight/ir-2.log.gz`: !409642 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !405255, file: !51, line: 100, baseType: !409643, size: 64, offset: 128)
- `proto-fair-rotation-20261014-preflight/ir-2.log.gz`: !411410 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !411407, file: !868, line: 625, baseType: !181, size: 64, offset: 128)
- `proto-fair-rotation-20261014-preflight/ir-2.log.gz`: !413212 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 25 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-fair-rotation-20261014-preflight.tar.gz.001.csv](proto-fair-rotation-20261014-preflight.tar.gz.001.csv).
