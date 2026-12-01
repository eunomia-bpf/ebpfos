# proto-llist-add-20261014-02

Recorded 2026-10-10 from `results/proto-llist-add-20261014-02`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto llist add 20261014 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-llist-add-20261014-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-llist-add-20261014-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !11, splitDebugInlining: false, nameTableKind: None)
- `proto-llist-add-20261014-02/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-llist-add-20261014-02/control-build.log.gz`: /workspaces/repository/results/proto-llist-add-20261014-02/work/sources/llist-add-verified-steps/control.cpp:56:105: error: deduced conflicting types ('int' vs 'unsigned int') for initializer list element type
- `proto-llist-add-20261014-02/selection.json.gz`: per_function.failure_cause=verifier_limit: The sequence of # jumps is too complex.
- `proto-llist-add-20261014-02/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-llist-add-20261014-02/work/sources/llist-add-verified-steps/control.cpp", "/workspaces/repository/results/proto-llist-add-20261014-02/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-llist-add-20261014-02/work/control"], "rc": 1}
- `proto-llist-add-20261014-02/control-build.log.gz`: 1 error generated.
- `proto-llist-add-20261014-02/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/llist-add-verified-steps/run.py", line 10, in command
- `proto-llist-add-20261014-02/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-llist-add-20261014-02/work/sources/llist-add-verified-steps/control.cpp:56:105: error: deduced conflicting types ('int' vs 'unsigned int') for initializer list element type
- `proto-llist-add-20261014-02/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 53 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-llist-add-20261014-02.001.csv](proto-llist-add-20261014-02.001.csv).
