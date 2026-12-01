# proto-devkmsg-latch-20261014-01

Recorded 2026-10-10 from `results/proto-devkmsg-latch-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto devkmsg latch 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-devkmsg-latch-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-devkmsg-latch-20261014-01/scoped-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-devkmsg-latch-20261014-01/source-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-devkmsg-latch-20261014-01/reader-build.log.gz`: /workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/sources/devkmsg-latch-verified-steps/fixture.h:17:106: error: unexpected type name 'U64': expected expression
- `proto-devkmsg-latch-20261014-01/reader-build.log.gz`: /workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/sources/devkmsg-latch-verified-steps/fixture.h:17:120: error: unexpected type name 'U64': expected expression
- `proto-devkmsg-latch-20261014-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/sources/devkmsg-latch-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/reader.bc"], "rc": 1}
- `proto-devkmsg-latch-20261014-01/reader-build.log.gz`: In file included from /workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/sources/devkmsg-latch-verified-steps/reader.bpf.c:2:
- `proto-devkmsg-latch-20261014-01/failure.log.gz`: /workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/sources/devkmsg-latch-verified-steps/fixture.h:17:228: error: expected ')'
- `proto-devkmsg-latch-20261014-01/failure.log.gz`: /workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/sources/devkmsg-latch-verified-steps/fixture.h:17:218: note: to match this '('
- `proto-devkmsg-latch-20261014-01/failure.log.gz`: /workspaces/repository/results/proto-devkmsg-latch-20261014-01/work/sources/devkmsg-latch-verified-steps/fixture.h:17:233: error: expected expression

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-devkmsg-latch-20261014-01.001.csv](proto-devkmsg-latch-20261014-01.001.csv).
