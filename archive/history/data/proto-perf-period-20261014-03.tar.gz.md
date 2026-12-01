# proto-perf-period-20261014-03.tar.gz

Recorded 2026-10-10 from `results/proto-perf-period-20261014-03.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto perf period 20261014 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-perf-period-20261014-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-perf-period-20261014-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-perf-period-20261014-03/ir-16.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-perf-period-20261014-03/control-build.log.gz`: /workspaces/repository/results/proto-perf-period-20261014-03/work/sources/perf-period-verified-steps/control.cpp:24:12: error: unused function 'get' [-Werror,-Wunused-function]
- `proto-perf-period-20261014-03/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-perf-period-20261014-03/work/sources/perf-period-verified-steps/control.cpp:24:12: error: unused function 'get' [-Werror,-Wunused-function]
- `proto-perf-period-20261014-03/existing-bindings.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/results/proto-perf-period-20261014-03/work/kop-bindings.so", "-passes=ebpfos-koperation-bindings", "/workspaces/repository/results/proto-perf-period-20261014-03/work/scope.bc", "-o", "/workspaces/repository/results/proto-perf-period-20261014-03/work/bound.bc"], "rc": 0}
- `proto-perf-period-20261014-03/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-perf-period-20261014-03/work/sources/perf-period-verified-steps/control.cpp", "/workspaces/repository/results/proto-perf-period-20261014-03/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-perf-period-20261014-03/work/control"], "rc": 1}
- `proto-perf-period-20261014-03/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/perf-period-verified-steps/run.py", line 10, in command
- `proto-perf-period-20261014-03/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 54 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-perf-period-20261014-03.tar.gz.001.csv](proto-perf-period-20261014-03.tar.gz.001.csv).
