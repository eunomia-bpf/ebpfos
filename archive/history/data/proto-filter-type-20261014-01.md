# proto-filter-type-20261014-01

Recorded 2026-10-10 from `results/proto-filter-type-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto filter type 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-filter-type-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-filter-type-20261014-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-filter-type-20261014-01/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-filter-type-20261014-01/control-build.log.gz`: /workspaces/repository/results/proto-filter-type-20261014-01/work/sources/filter-type-verified-steps/control.cpp:40:12: error: unused function 'get' [-Werror,-Wunused-function]
- `proto-filter-type-20261014-01/selection.json.gz`: per_function.failure_cause=verifier_limit: BPF program is too large. Processed # insn
- `proto-filter-type-20261014-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-filter-type-20261014-01/work/sources/filter-type-verified-steps/control.cpp", "/workspaces/repository/results/proto-filter-type-20261014-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-filter-type-20261014-01/work/control"], "rc": 1}
- `proto-filter-type-20261014-01/control-build.log.gz`: 1 error generated.
- `proto-filter-type-20261014-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/filter-type-verified-steps/run.py", line 10, in command
- `proto-filter-type-20261014-01/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-filter-type-20261014-01/work/sources/filter-type-verified-steps/control.cpp:40:12: error: unused function 'get' [-Werror,-Wunused-function]
- `proto-filter-type-20261014-01/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 48 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-filter-type-20261014-01/literals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-filter-type-20261014-01.001.csv](proto-filter-type-20261014-01.001.csv).
