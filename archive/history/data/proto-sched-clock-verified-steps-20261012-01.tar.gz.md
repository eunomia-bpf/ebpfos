# proto-sched-clock-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-sched-clock-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/sched-clock-verified-steps/README.md](../../../experiments/proto/archive/loops/sched-clock-verified-steps/README.md):

> See analysis, measurements,
> comparisons, native controls,
> instructions, layout, GS setup
> and attempts. Compressed raw:
> `results/proto-sched-clock-verified-steps-20261012-01/` through `-04/`.

Recorded command/input/tool observations:

- `proto-sched-clock-verified-steps-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-sched-clock-verified-steps-20261012-01/source-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !98, globals: !285, splitDebugInlining: false, nameTableKind: None)
- `proto-sched-clock-verified-steps-20261012-01/source-ir.log.gz`: !293 = distinct !DICompileUnit(language: DW_LANG_C11, file: !294, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !295, retainedTypes: !1223, globals: !8071, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-sched-clock-verified-steps-20261012-01/shape-0.log.gz`: LLVM ERROR: Unresolved source global
- `proto-sched-clock-verified-steps-20261012-01/source-ir.log.gz`: !5530 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !5517, file: !671, line: 1318, baseType: !232, size: 8, offset: 392)
- `proto-sched-clock-verified-steps-20261012-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-sched-clock-verified-steps-20261012-01/work/shape", "/workspaces/repository/results/proto-sched-clock-verified-steps-20261012-01/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-sched-clock-verified-steps-20261012-01/work/0.bc", "/workspaces/repository/results/proto-sched-clock-verified-steps-20261012-01/work/source-opcodes.o"], "rc": -6}
- `proto-sched-clock-verified-steps-20261012-01/source-opcode-codegen.log.gz`: {"argv": ["llc-18", "-mtriple=x86_64-linux-gnu", "-filetype=obj", "/workspaces/repository/results/proto-sched-clock-verified-steps-20261012-01/work/source.bc", "-o", "/workspaces/repository/results/proto-sched-clock-verified-steps-20261012-01/work/source-opcodes.o"], "rc": 0}
- `proto-sched-clock-verified-steps-20261012-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/sched-clock-verified-steps/run.py", line 29, in main
- `proto-sched-clock-verified-steps-20261012-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/sched-clock-verified-steps/run.py", line 10, in command
- `proto-sched-clock-verified-steps-20261012-01/failure.log.gz`: RuntimeError: shape-0: LLVM ERROR: Unresolved source global

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 24 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-sched-clock-verified-steps-20261012-01.tar.gz.001.csv](proto-sched-clock-verified-steps-20261012-01.tar.gz.001.csv).
