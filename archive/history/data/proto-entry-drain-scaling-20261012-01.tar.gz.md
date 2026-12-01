# proto-entry-drain-scaling-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-entry-drain-scaling-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/entry-drain-scaling/README.md](../../../experiments/proto/archive/runtime/entry-drain-scaling/README.md):

> Analysis, summary, per-copy timings,
> admission, attempts.
> Raw: `results/proto-entry-drain-scaling-20261012-01/` through `-07/`, compressed.
> The final result is `-07/`; earlier build, limit, nullable-argument and log-capacity
> failures remain separate. Image SHA256 `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`:
> L1 Linux 7.1.8 #2, built with Clang/LLD 18.1.3. It is the existing RT/U image,
> not a claim of an unmodified upstream kernel.

Recorded command/input/tool observations:

- `proto-entry-drain-scaling-20261012-01/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-entry-drain-scaling-20261012-01/bpf-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !31, globals: !34, splitDebugInlining: false, nameTableKind: None)
- `proto-entry-drain-scaling-20261012-01/bpf-ir.log.gz`: !96 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-entry-drain-scaling-20261012-01/control-build.log.gz`: /workspaces/repository/results/proto-entry-drain-scaling-20261012-01/work/source/control.cpp:28:3: error: must use 'struct' tag to refer to type 'scaling_data' in this scope
- `proto-entry-drain-scaling-20261012-01/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-entry-drain-scaling-20261012-01/work/source/control.cpp:28:3: error: must use 'struct' tag to refer to type 'scaling_data' in this scope
- `proto-entry-drain-scaling-20261012-01/control-build.log.gz`: 1 error generated.
- `proto-entry-drain-scaling-20261012-01/bpf-ir.log.gz`: !83 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !75, file: !6, line: 23, baseType: !33, size: 32, offset: 320)
- `proto-entry-drain-scaling-20261012-01/bpf-ir.log.gz`: !489 = !DILocalVariable(name: "error", scope: !482, file: !171, line: 69, type: !33)
- `proto-entry-drain-scaling-20261012-01/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-entry-drain-scaling-20261012-01.tar.gz.001.csv](proto-entry-drain-scaling-20261012-01.tar.gz.001.csv).
