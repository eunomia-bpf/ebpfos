# proto-constant-table-outline-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-constant-table-outline-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/constant-table-outlined-comparisons/README.md](../../../experiments/proto/archive/loops/constant-table-outlined-comparisons/README.md):

> Analysis, measurements, deltas,
> function sizes, cases, coverage.
> Raw is compressed under `results/proto-constant-table-outline-20261014-preflight/`,
> `-01/` and `-02/`; canonical IR/BTF/images are never copied.

Recorded command/input/tool observations:

- `proto-constant-table-outline-20261014-preflight/ir-2-2.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-constant-table-outline-20261014-preflight/ir-2-2.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-constant-table-outline-20261014-preflight/ir-2-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-constant-table-outline-20261014-preflight/ir-2-2.log.gz`: br i1 %0, label %invalid, label %dispatch, !dbg !135
- `proto-constant-table-outline-20261014-preflight/ir-2-2.log.gz`: invalid:                                          ; preds = %dispatch, %guard
- `proto-constant-table-outline-20261014-preflight/ir-2-2.log.gz`: switch i64 %4, label %invalid [
- `proto-constant-table-outline-20261014-preflight/ir-2-0.log.gz`: invalid:                                          ; preds = %dispatch, %guard
- `proto-constant-table-outline-20261014-preflight/ir-2-0.log.gz`: switch i64 %4, label %invalid [
- `proto-constant-table-outline-20261014-preflight/ir-2-0.log.gz`: !51 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 88 regular files and read 53 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-constant-table-outline-20261014-preflight.tar.gz.001.csv](proto-constant-table-outline-20261014-preflight.tar.gz.001.csv).
