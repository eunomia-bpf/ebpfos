# proto-strpbrk-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-strpbrk-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/strpbrk-verified-steps/README.md](../../../experiments/proto/archive/loops/strpbrk-verified-steps/README.md):

> See analysis, measurements,
> comparisons, native controls,
> examples and attempts.
> Compressed raw: `results/proto-strpbrk-verified-steps-20261012-01/` through
> `-03/`.

Recorded command/input/tool observations:

- `proto-strpbrk-verified-steps-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-strpbrk-verified-steps-20261012-01/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !145, globals: !3928, splitDebugInlining: false, nameTableKind: None)
- `proto-strpbrk-verified-steps-20261012-01/source-ir.log.gz`: !3934 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3935, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3936, retainedTypes: !4201, globals: !7592, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-strpbrk-verified-steps-20261012-01/shape-0.log.gz`: LLVM ERROR: Unexpected source closure
- `proto-strpbrk-verified-steps-20261012-01/source-ir.log.gz`: !3209 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3202, file: !17, line: 100, baseType: !3210, size: 64, offset: 128)
- `proto-strpbrk-verified-steps-20261012-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-strpbrk-verified-steps-20261012-01/work/shape", "/workspaces/repository/results/proto-strpbrk-verified-steps-20261012-01/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-strpbrk-verified-steps-20261012-01/work/0.bc"], "rc": -6}
- `proto-strpbrk-verified-steps-20261012-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-strpbrk-verified-steps-20261012-01/work/sources/strpbrk-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-strpbrk-verified-steps-20261012-01/work/reader.bc"], "rc": 0}
- `proto-strpbrk-verified-steps-20261012-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/strpbrk-verified-steps/run.py", line 27, in main
- `proto-strpbrk-verified-steps-20261012-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/strpbrk-verified-steps/run.py", line 10, in command
- `proto-strpbrk-verified-steps-20261012-01/failure.log.gz`: RuntimeError: shape-0: LLVM ERROR: Unexpected source closure

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-strpbrk-verified-steps-20261012-01.tar.gz.001.csv](proto-strpbrk-verified-steps-20261012-01.tar.gz.001.csv).
