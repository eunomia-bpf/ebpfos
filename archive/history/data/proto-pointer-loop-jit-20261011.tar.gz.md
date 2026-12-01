# proto-pointer-loop-jit-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-pointer-loop-jit-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/pointer-loop-jit/README.md](../../../experiments/proto/archive/loops/pointer-loop-jit/README.md):

> Analysis, admission counts, completion counts,
> unchanged bodies, samples, native records,
> named checks, attempts, guests.
> Raw: `results/proto-pointer-loop-jit-20261011/`, compressed and retained.
> The first attempt admits all six objects but executes none because obsolete
> globals enlarge the map; that failure and its compiler-side repair are retained.

Recorded command/input/tool observations:

- `proto-pointer-loop-jit-20261011/attempt-1/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-pointer-loop-jit-20261011/attempt-1/4-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-pointer-loop-jit-20261011/attempt-1/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-pointer-loop-jit-20261011/README.md.gz`: # Execute the admitted watermark and XArray loop steps
- `proto-pointer-loop-jit-20261011/README.md.gz`: **Question:** Do the previously admitted real `__zone_watermark_ok` and
- `proto-pointer-loop-jit-20261011/README.md.gz`: **Result:** All **45,864 watermark** and **4,320 XArray** completions match.
- `proto-pointer-loop-jit-20261011/analysis.md.gz`: all cursor fields and tree bytes. Completed and invalid-phase entries must
- `proto-pointer-loop-jit-20261011/analysis.md.gz`: leave all storage unchanged. [summary.csv](summary.csv) records 190,379 watermark
- `proto-pointer-loop-jit-20261011/analysis.md.gz`: 3,736. All objects admitted, but the harness returned 4 before test-run.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 275 regular files and read 125 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-pointer-loop-jit-20261011/attempt-1/xarray-native-reference.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-pointer-loop-jit-20261011/final/xarray-native-reference.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-pointer-loop-jit-20261011.tar.gz.001.csv](proto-pointer-loop-jit-20261011.tar.gz.001.csv).
