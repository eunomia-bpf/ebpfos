# proto-bug-prefix-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-bug-prefix-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bug-prefix-verified-steps/README.md](../../../experiments/proto/archive/loops/bug-prefix-verified-steps/README.md):

> Compressed raw: `results/proto-bug-prefix-20261014-preflight/`, `results/proto-bug-prefix-20261014-01/` and `results/proto-bug-prefix-20261014-02/`; analysis, attempts.csv, context.csv. Attempt 01 fails only host outlining on the conditional entry; attempt 02's separate guests and first extraction pass. The inherited unused-parser-main return warning remains raw. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

Recorded command/input/tool observations:

- `proto-bug-prefix-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-bug-prefix-20261014-01/outline-region.log.gz`: LLVM ERROR: Expected source entry edge
- `proto-bug-prefix-20261014-01/failure.log.gz`: RuntimeError: outline-region: LLVM ERROR: Expected source entry edge
- `proto-bug-prefix-20261014-01/shape-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "/workspaces/repository/results/proto-bug-prefix-20261014-01/work/sources/bug-prefix-verified-steps/shape.cpp", "-o", "/workspaces/repository/results/proto-bug-prefix-20261014-01/work/shape"], "rc": 0}
- `proto-bug-prefix-20261014-01/shape-build.log.gz`: In file included from /workspaces/repository/results/proto-bug-prefix-20261014-01/work/sources/bug-prefix-verified-steps/shape.cpp:3:
- `proto-bug-prefix-20261014-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/bug-prefix-verified-steps/run.py", line 23, in main
- `proto-bug-prefix-20261014-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/bug-prefix-verified-steps/run.py", line 10, in command

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 12 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-bug-prefix-20261014-01.tar.gz.001.csv](proto-bug-prefix-20261014-01.tar.gz.001.csv).
