# proto-continuation-runtime-ceiling-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-runtime-ceiling-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-runtime-ceiling/README.md](../../../experiments/proto/archive/loops/continuation-runtime-ceiling/README.md):

> Analysis, measurements, execution,
> constant control, dynamic one,
> eight, 32,
> 127, 128,
> guards, Linux controls, interfaces,
> BTF fields, code comparison,
> layout, allocations, attempts.
>
> Compressed raw: `results/proto-continuation-runtime-ceiling-20261012-01/`
> (failed host build) and `results/proto-continuation-runtime-ceiling-20261012-02/`
> (completed guests).
>
> ```sh
> python3 experiments/proto/archive/loops/continuation-runtime-ceiling/run.py --out results/<fresh-run>
> python3 experiments/proto/archive/loops/continuation-runtime-ceiling/extract.py \
>   --raw results/proto-continuation-runtime-ceiling-20261012-02 \
>   --failed results/proto-continuation-runtime-ceiling-20261012-01
> ```

Recorded command/input/tool observations:

- `proto-continuation-runtime-ceiling-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-continuation-runtime-ceiling-20261012-01/ir-1000.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-runtime-ceiling-20261012-01/ir-1000.log.gz`: !81 = distinct !DICompileUnit(language: DW_LANG_C11, file: !82, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !83, retainedTypes: !224, globals: !3990, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-runtime-ceiling-20261012-01/control-build.log.gz`: /workspaces/repository/results/proto-continuation-runtime-ceiling-20261012-01/work/sources/continuation-runtime-ceiling/control.cpp:55:4: error: misleading indentation; statement is not part of the previous 'for' [-Werror,-Wmisleading-indentation]
- `proto-continuation-runtime-ceiling-20261012-01/control-build.log.gz`: /workspaces/repository/results/proto-continuation-runtime-ceiling-20261012-01/work/sources/continuation-runtime-ceiling/control.cpp:55:4: error: misleading indentation; statement is not part of the previous 'if' [-Werror,-Wmisleading-indentation]
- `proto-continuation-runtime-ceiling-20261012-01/ir-1000.log.gz`: switch i64 %9, label %invalid.phase [
- `proto-continuation-runtime-ceiling-20261012-01/ir-928.log.gz`: !406411 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-continuation-runtime-ceiling-20261012-01/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-continuation-runtime-ceiling-20261012-01/work/sources/continuation-runtime-ceiling/control.cpp:55:4: error: misleading indentation; statement is not part of the previous 'for' [-Werror,-Wmisleading-indentation]
- `proto-continuation-runtime-ceiling-20261012-01/failure.log.gz`: /workspaces/repository/results/proto-continuation-runtime-ceiling-20261012-01/work/sources/continuation-runtime-ceiling/control.cpp:55:4: error: misleading indentation; statement is not part of the previous 'if' [-Werror,-Wmisleading-indentation]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 45 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-runtime-ceiling-20261012-01.tar.gz.001.csv](proto-continuation-runtime-ceiling-20261012-01.tar.gz.001.csv).
