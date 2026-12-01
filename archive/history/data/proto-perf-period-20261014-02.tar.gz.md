# proto-perf-period-20261014-02.tar.gz

Recorded 2026-10-10 from `results/proto-perf-period-20261014-02.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/atomic-result-aggregate-layout.md](../../../docs/lessons/atomic-result-aggregate-layout.md):

> The October 14 period-counter prototype/CSV
> repeats the unsupported-carried-aggregate boundary in
> `results/proto-perf-period-20261014-02/`, before KVM. Here the aggregate is
> constructed from known scalar insertions, so LLVM's existing inserted-value
> and instruction simplification can expose the success flag and returned old
> counter separately before saving cross-block values. Both source predicates
> remain; this is not general packed or aggregate-PHI support. The existing
> unlocked operation is retained exactly. The final separate KVM pair (`-04/`)
> matches1332 originals/2664 compiled calls, including270 failed exchanges that
> return a negative counter and must return zero rather than the failed
> quotient. Every saved record is reconstructed; no source cap or budget changes.

Recorded command/input/tool observations:

- `proto-perf-period-20261014-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-perf-period-20261014-02/ir-0.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-perf-period-20261014-02/ir-0.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-perf-period-20261014-02/shape-1.log.gz`: LLVM ERROR: Unsupported carried value
- `proto-perf-period-20261014-02/failure.log.gz`: RuntimeError: shape-1: LLVM ERROR: Unsupported carried value
- `proto-perf-period-20261014-02/existing-bindings.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/results/proto-perf-period-20261014-02/work/kop-bindings.so", "-passes=ebpfos-koperation-bindings", "/workspaces/repository/results/proto-perf-period-20261014-02/work/scope.bc", "-o", "/workspaces/repository/results/proto-perf-period-20261014-02/work/bound.bc"], "rc": 0}
- `proto-perf-period-20261014-02/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-perf-period-20261014-02/work/sources/perf-period-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-perf-period-20261014-02/work/reader.bc"], "rc": 0}
- `proto-perf-period-20261014-02/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/perf-period-verified-steps/run.py", line 34, in main
- `proto-perf-period-20261014-02/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/perf-period-verified-steps/run.py", line 10, in command

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 32 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-perf-period-20261014-02.tar.gz.001.csv](proto-perf-period-20261014-02.tar.gz.001.csv).
