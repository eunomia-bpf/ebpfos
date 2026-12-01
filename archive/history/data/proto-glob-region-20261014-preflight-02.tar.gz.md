# proto-glob-region-20261014-preflight-02.tar.gz

Recorded 2026-10-10 from `results/proto-glob-region-20261014-preflight-02.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/glob-class-outlined-region/analysis.md](../../../experiments/proto/archive/loops/glob-class-outlined-region/analysis.md):

> `results/proto-glob-region-20261014-preflight/` contains the first source
> extraction and successful control builds for graph inspection; variants 1
> and 2 were still identical. No guest ran. In
> `results/proto-glob-region-20261014-preflight-02/`, LLVM validation rejected
> the new call without a debug location before BPF code generation for variant
> 2. No guest ran. Adding its caller location repairs IR construction, with
> no source operation change. The failed attempt is retained, not credited as
> a verifier refusal. The existing callable-metadata lesson records this recurrence.

Recorded command/input/tool observations:

- `proto-glob-region-20261014-preflight-02/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-glob-region-20261014-preflight-02/ir-1.log.gz`: !37 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-glob-region-20261014-preflight-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-glob-region-20261014-preflight-02/failure.log.gz`: RuntimeError: shape-2: inlinable function call in a function with debug info must have a !dbg location
- `proto-glob-region-20261014-preflight-02/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-glob-region-20261014-preflight-02/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-glob-region-20261014-preflight-02/ir-1.log.gz`: !50 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-glob-region-20261014-preflight-02/ir-0.log.gz`: !50 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-glob-region-20261014-preflight-02/shape-build.log.gz`: /workspaces/repository/results/proto-glob-region-20261014-preflight-02/work/sources/glob-class-outlined-region/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 34 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-glob-region-20261014-preflight-02.tar.gz.001.csv](proto-glob-region-20261014-preflight-02.tar.gz.001.csv).
