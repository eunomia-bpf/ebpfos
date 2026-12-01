# proto-continuation-local-output-relocation-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-local-output-relocation-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-local-output-relocation/README.md](../../../experiments/proto/archive/loops/continuation-local-output-relocation/README.md):

> ```sh
> python3 experiments/proto/archive/loops/continuation-local-output-relocation/run.py --out results/proto-local-move-repeat
> python3 experiments/proto/archive/loops/continuation-local-output-relocation/extract.py --raw results/proto-local-move-repeat --failed results/proto-continuation-local-output-relocation-20261012-01
> ```

Recorded command/input/tool observations:

- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: !15 = distinct !DICompileUnit(language: DW_LANG_C11, file: !16, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !17, globals: !21, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: !75 = distinct !DICompileUnit(language: DW_LANG_C11, file: !76, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !77, retainedTypes: !218, globals: !3989, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: br i1 %149, label %pending43, label %child.failed, !dbg !406635
- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: switch i64 %7, label %invalid.phase [
- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-local-output-relocation-20261012-01/ir-201.log.gz`: switch i64 %47, label %invalid.phase [
- `proto-continuation-local-output-relocation-20261012-01/ir-101.log.gz`: !406413 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-continuation-local-output-relocation-20261012-01/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-continuation-local-output-relocation-20261012-01/work/sources/continuation-local-output-relocation/control.cpp:48:4: error: misleading indentation; statement is not part of the previous 'for' [-Werror,-Wmisleading-indentation]
- `proto-continuation-local-output-relocation-20261012-01/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 58 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-local-output-relocation-20261012-01.tar.gz.001.csv](proto-continuation-local-output-relocation-20261012-01.tar.gz.001.csv).
