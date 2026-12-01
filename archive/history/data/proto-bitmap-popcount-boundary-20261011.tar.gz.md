# proto-bitmap-popcount-boundary-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-bitmap-popcount-boundary-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bitmap-popcount-boundary/README.md](../../../experiments/proto/archive/loops/bitmap-popcount-boundary/README.md):

> Analysis, admission,
> native comparisons, native summary,
> named checks, shapes, BTF,
> initial loads, BTF repair,
> unchanged code, host attempts,
> guests, selected WK row.
> Raw: `results/proto-bitmap-popcount-boundary-20261011/` (compressed).
> The existing repeated-proof lesson
> and unnamed-parameter lesson
> are updated.

Recorded command/input/tool observations:

- `proto-bitmap-popcount-boundary-20261011/6-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-popcount-boundary-20261011/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-popcount-boundary-20261011/4-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-bitmap-popcount-boundary-20261011/btf-host-failed-btf-check-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/bitmap-popcount-boundary/check-btf.cpp:21:80: error: non-constant-expression cannot be narrowed from type 'size_type' (aka 'unsigned long') to '__u32' (aka 'unsigned int') in initializer list [-Wc++11-narrowing]
- `proto-bitmap-popcount-boundary-20261011/btf-host-failed-runner.log.gz`: RuntimeError: btf-check-build: /workspaces/repository/experiments/proto/archive/loops/bitmap-popcount-boundary/check-btf.cpp:21:80: error: non-constant-expression cannot be narrowed from type 'size_type' (aka 'unsigned long') to '__u32' (aka 'unsigned int') in initializer list [-Wc++11-narrowing]
- `proto-bitmap-popcount-boundary-20261011/1-shape.log.gz`: {"argv": ["/workspaces/repository/results/proto-bitmap-popcount-boundary-20261011/work/shape", "/workspaces/repository/results/proto-bitmap-popcount-boundary-20261011/work/driver.bc", "global_helper", "global", "unbounded", "/workspaces/repository/results/proto-bitmap-popcount-boundary-20261011/work/1.bc"], "rc": 0}
- `proto-bitmap-popcount-boundary-20261011/1-shape.log.gz`: global_helper,global,unbounded,2,1
- `proto-bitmap-popcount-boundary-20261011/corrected-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-bitmap-popcount-boundary-20261011/extract.log.gz`: "processed": 2203,
- `proto-bitmap-popcount-boundary-20261011/extract.log.gz`: "processed": 96,
- `proto-bitmap-popcount-boundary-20261011/extract.log.gz`: "processed": 83,

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 263 regular files and read 150 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-bitmap-popcount-boundary-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-popcount-boundary-20261011/initial/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-popcount-boundary-20261011/initial/5-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-popcount-boundary-20261011/initial/7-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-popcount-boundary-20261011/initial/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-popcount-boundary-20261011/initial/4-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-popcount-boundary-20261011/5-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-popcount-boundary-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

15 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-bitmap-popcount-boundary-20261011.tar.gz.001.csv](proto-bitmap-popcount-boundary-20261011.tar.gz.001.csv).
