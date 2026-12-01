# proto-orphaned-group-20261013-01

Recorded 2026-10-10 from `results/proto-orphaned-group-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/orphaned-group-verified-steps/analysis.md](../../../experiments/proto/archive/loops/orphaned-group-verified-steps/analysis.md):

> `results/proto-orphaned-group-inspect-20261013/` retains host-only extraction,
> layout discovery and selected original IR. Its first diagnostic lookup expected
> an exact printed signature and raised `ValueError` after successful extraction;
> a corrected lookup read the body. A later host edit script's quoting error
> left the inherited controller unadapted. Attempt `results/proto-orphaned-group-20261013-01/`
> compiled the actual source and finite forms but failed the controller build on
> old fixture fields, before KVM. Attempt `-02/` repeats extraction/layout checks
> and succeeds with the adapted C++ controller. No failed attempt receives an
> execution verdict. Inspection temporaries were removed after compression;
> canonical IR, BTF and images were never copied. Attempts.

Recorded command/input/tool observations:

- `proto-orphaned-group-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-orphaned-group-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-orphaned-group-20261013-01/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-orphaned-group-20261013-01/control-build.log.gz`: /workspaces/repository/results/proto-orphaned-group-20261013-01/work/sources/orphaned-group-verified-steps/control.cpp:24:114: error: use of undeclared identifier 'SENTINEL_WORD'
- `proto-orphaned-group-20261013-01/control-build.log.gz`: /workspaces/repository/results/proto-orphaned-group-20261013-01/work/sources/orphaned-group-verified-steps/control.cpp:36:4: error: no matching function for call to 'initialize'
- `proto-orphaned-group-20261013-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-orphaned-group-20261013-01/work/sources/orphaned-group-verified-steps/control.cpp", "/workspaces/repository/results/proto-orphaned-group-20261013-01/work/native.o", "/workspaces/repository/results/proto-orphaned-group-20261013-01/work/traced.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-orphaned-group-20261013-01/work
- `proto-orphaned-group-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-orphaned-group-20261013-01/work/sources/orphaned-group-verified-steps/control.cpp:42:93: error: no member named 'ip' in 'Plan'
- `proto-orphaned-group-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-orphaned-group-20261013-01/work/sources/orphaned-group-verified-steps/control.cpp:64:47: error: use of undeclared identifier 'SENTINEL_WORD'
- `proto-orphaned-group-20261013-01/failure.log.gz`: 64 |    initialize(s,p,ADDRESS_BASE,ADDRESS_BASE+8*SENTINEL_WORD);U64 ref=expected(p);const auto &n=oracleCases[p.id];if(ref!=n.result)return 3;

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 52 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-orphaned-group-20261013-01.001.csv](proto-orphaned-group-20261013-01.001.csv).
