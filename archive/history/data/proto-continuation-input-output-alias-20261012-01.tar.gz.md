# proto-continuation-input-output-alias-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-input-output-alias-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-input-output-alias/README.md](../../../experiments/proto/archive/loops/continuation-input-output-alias/README.md):

> See analysis, measurements,
> execution, native layouts and
> store comparisons. Raw logs and full memory images remain under
> `results/proto-continuation-input-output-alias-20261012-01/` and `-02/`.

Recorded command/input/tool observations:

- `proto-continuation-input-output-alias-20261012-01/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-input-output-alias-20261012-01/ir-201.log.gz`: !54 = distinct !DICompileUnit(language: DW_LANG_C11, file: !55, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !56, retainedTypes: !198, globals: !3972, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-input-output-alias-20261012-01/ir-201.log.gz`: !3978 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3979, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3980, retainedTypes: !4245, globals: !7636, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-input-output-alias-20261012-01/ir-201.log.gz`: br i1 %76, label %call.return, label %child.failed, !dbg !406621
- `proto-continuation-input-output-alias-20261012-01/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-input-output-alias-20261012-01/ir-201.log.gz`: switch i64 %4, label %invalid.phase [
- `proto-continuation-input-output-alias-20261012-01/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-input-output-alias-20261012-01/ir-101.log.gz`: !406399 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-continuation-input-output-alias-20261012-01/failure.log.gz`: RuntimeError: control-build: In file included from /workspaces/repository/results/proto-continuation-input-output-alias-20261012-01/work/sources/continuation-input-output-alias/control.cpp:10:
- `proto-continuation-input-output-alias-20261012-01/failure.log.gz`: /workspaces/repository/results/proto-continuation-input-output-alias-20261012-01/work/sources/continuation-input-output-alias/cases.h:11:3: error: misleading indentation; statement is not part of the previous 'for' [-Werror,-Wmisleading-indentation]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 57 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-input-output-alias-20261012-01.tar.gz.001.csv](proto-continuation-input-output-alias-20261012-01.tar.gz.001.csv).
