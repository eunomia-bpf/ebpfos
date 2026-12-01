# proto-trace-array-find-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-trace-array-find-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/trace-array-find-verified-steps/README.md](../../../experiments/proto/archive/loops/trace-array-find-verified-steps/README.md):

> Analysis, measurements, comparisons,
> native controls, attempts. Compressed raw:
> `results/proto-trace-array-find-verified-steps-20261012-01/` and `-02/`.
> The first native run matches every answer but nine traces exceed the fixture's
> 16,384-event buffer. Enlarging diagnostic storage to 32,768 events and the
> controller timeout guard allows the second run to retain complete evidence.
> Both guests pass on that retry; the first failure remains recorded.

Recorded command/input/tool observations:

- `proto-trace-array-find-verified-steps-20261012-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-trace-array-find-verified-steps-20261012-01/ir-16.log.gz`: !45 = distinct !DICompileUnit(language: DW_LANG_C11, file: !46, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-trace-array-find-verified-steps-20261012-01/ir-16.log.gz`: !47 = distinct !DICompileUnit(language: DW_LANG_C11, file: !48, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-trace-array-find-verified-steps-20261012-01/ir-16.log.gz`: !404 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !405}
- `proto-trace-array-find-verified-steps-20261012-01/ir-16.log.gz`: !1205 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1206}
- `proto-trace-array-find-verified-steps-20261012-01/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/1.bc", "-o", "/workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/1.o"], "rc": 0}
- `proto-trace-array-find-verified-steps-20261012-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/shape", "/workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/0.bc"], "rc": 0}
- `proto-trace-array-find-verified-steps-20261012-01/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/0.o"], "rc": 0}
- `proto-trace-array-find-verified-steps-20261012-01/native/kernel.log.gz`: [    2.040488] control (74) used greatest stack depth: 13680 bytes left
- `proto-trace-array-find-verified-steps-20261012-01/stack-1.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/1.o"], "rc": 0}
- `proto-trace-array-find-verified-steps-20261012-01/stack-1.log.gz`: File: /workspaces/repository/results/proto-trace-array-find-verified-steps-20261012-01/work/1.o

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 56 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-trace-array-find-verified-steps-20261012-01.tar.gz.001.csv](proto-trace-array-find-verified-steps-20261012-01.tar.gz.001.csv).
