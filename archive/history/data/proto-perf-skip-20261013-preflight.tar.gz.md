# proto-perf-skip-20261013-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-perf-skip-20261013-preflight.tar.gz`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/perf-skip-verified-steps/README.md](../../../experiments/proto/archive/loops/perf-skip-verified-steps/README.md):

> Setup `results/proto-perf-skip-20261013-preflight/` retains a missing fixture-header build failure fixed before extraction. First pair `results/proto-perf-skip-20261014-01/` matches all comparisons but its verbose negative log saturates 64 MiB and returns ENOSPC. Final `-02/` uses statistics-only negative logging and confirms E2BIG; actual code and relocation sections and both guest case streams match. Debug paths differ with rebuild directories; complete ELF/bitcode identity is not claimed. Accepted-body logs remain verbose. Attempts separates the pairs and the corrected host reporting assertion.

Recorded command/input/tool observations:

- `proto-perf-skip-20261013-preflight/ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-perf-skip-20261013-preflight/shape-build.log.gz`: experiments/proto/archive/loops/perf-skip-verified-steps/shape.cpp:7:10: fatal error: 'fixture.h' file not found
- `proto-perf-skip-20261013-preflight/shape-build-complete.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "experiments/proto/archive/loops/perf-skip-verified-steps/shape.cpp", "-o", "results/proto-perf-skip-20261013-preflight/shape"], "rc": 0}
- `proto-perf-skip-20261013-preflight/shape-build-complete.log.gz`: In file included from experiments/proto/archive/loops/perf-skip-verified-steps/shape.cpp:3:
- `proto-perf-skip-20261013-preflight/shape-build-complete.log.gz`: experiments/proto/archive/loops/perf-skip-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-perf-skip-20261013-preflight/shape-build.log.gz`: experiments/proto/archive/loops/perf-skip-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-perf-skip-20261013-preflight/shape-build.log.gz`: 1 warning and 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-perf-skip-20261013-preflight.tar.gz.001.csv](proto-perf-skip-20261013-preflight.tar.gz.001.csv).
