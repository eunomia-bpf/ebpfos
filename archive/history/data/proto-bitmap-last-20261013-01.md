# proto-bitmap-last-20261013-01

Recorded 2026-10-10 from `results/proto-bitmap-last-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bitmap-last-verified-steps/README.md](../../../experiments/proto/archive/loops/bitmap-last-verified-steps/README.md):

> Analysis, measurements, comparisons,
> native observations, boundaries, coverage,
> attempts. Compressed raw: `results/proto-bitmap-last-20261013-01/`
> through `-04/`.

Recorded command/input/tool observations:

- `proto-bitmap-last-20261013-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-bitmap-last-20261013-01/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !145, globals: !3928, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-last-20261013-01/source-ir.log.gz`: !3934 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3935, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3936, retainedTypes: !4201, globals: !7592, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-bitmap-last-20261013-01/reader-build.log.gz`: /workspaces/repository/results/proto-bitmap-last-20261013-01/work/sources/bitmap-last-verified-steps/fixture.h:3:32: error: expected external declaration
- `proto-bitmap-last-20261013-01/reader-build.log.gz`: /workspaces/repository/results/proto-bitmap-last-20261013-01/work/sources/bitmap-last-verified-steps/fixture.h:3:33: error: expected identifier or '('
- `proto-bitmap-last-20261013-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-bitmap-last-20261013-01/work/sources/bitmap-last-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-bitmap-last-20261013-01/work/reader.bc"], "rc": 1}
- `proto-bitmap-last-20261013-01/reader-build.log.gz`: In file included from /workspaces/repository/results/proto-bitmap-last-20261013-01/work/sources/bitmap-last-verified-steps/reader.bpf.c:2:
- `proto-bitmap-last-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-bitmap-last-20261013-01/work/sources/bitmap-last-verified-steps/reader.bpf.c:10:54: error: incomplete definition of type 'struct Store'
- `proto-bitmap-last-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-bitmap-last-20261013-01/work/sources/bitmap-last-verified-steps/reader.bpf.c:11:14: error: incomplete definition of type 'struct Store'
- `proto-bitmap-last-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-bitmap-last-20261013-01/work/sources/bitmap-last-verified-steps/reader.bpf.c:3:14: error: tentative definition has type 'struct Store' that is never completed

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 17 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-bitmap-last-20261013-01.001.csv](proto-bitmap-last-20261013-01.001.csv).
