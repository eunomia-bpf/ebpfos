# proto-trace-pid-20261013-01

Recorded 2026-10-10 from `results/proto-trace-pid-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto trace pid 20261013 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-trace-pid-20261013-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-trace-pid-20261013-01/source-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-trace-pid-20261013-01/reader-build.log.gz`: /workspaces/repository/results/proto-trace-pid-20261013-01/work/sources/trace-pid-verified-steps/fixture.h:24:59: error: unknown type name 'bool'
- `proto-trace-pid-20261013-01/reader-build.log.gz`: /workspaces/repository/results/proto-trace-pid-20261013-01/work/sources/trace-pid-verified-steps/fixture.h:26:2: error: use of undeclared identifier 'bool'
- `proto-trace-pid-20261013-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-trace-pid-20261013-01/work/sources/trace-pid-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-trace-pid-20261013-01/work/reader.bc"], "rc": 1}
- `proto-trace-pid-20261013-01/reader-build.log.gz`: In file included from /workspaces/repository/results/proto-trace-pid-20261013-01/work/sources/trace-pid-verified-steps/reader.bpf.c:2:
- `proto-trace-pid-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-trace-pid-20261013-01/work/sources/trace-pid-verified-steps/fixture.h:35:10: error: use of undeclared identifier 'bit'
- `proto-trace-pid-20261013-01/failure.log.gz`: /workspaces/repository/results/proto-trace-pid-20261013-01/work/sources/trace-pid-verified-steps/fixture.h:36:11: error: use of undeclared identifier 'upper'
- `proto-trace-pid-20261013-01/failure.log.gz`: fatal error: too many errors emitted, stopping now [-ferror-limit=]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 16 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-trace-pid-20261013-01.001.csv](proto-trace-pid-20261013-01.001.csv).
