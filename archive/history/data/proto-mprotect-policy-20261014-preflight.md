# proto-mprotect-policy-20261014-preflight

Recorded 2026-10-10 from `results/proto-mprotect-policy-20261014-preflight`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto mprotect policy 20261014 preflight. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: !45 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-mprotect-policy-20261014-preflight/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-mprotect-policy-20261014-preflight/failure.log.gz`: RuntimeError: shape-2: Load operand must be a pointer.
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-mprotect-policy-20261014-preflight/ir-1.log.gz`: !58 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-mprotect-policy-20261014-preflight/ir-0.log.gz`: !58 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-mprotect-policy-20261014-preflight/shape-build.log.gz`: /workspaces/repository/results/proto-mprotect-policy-20261014-preflight/work/sources/mprotect-policy-loop-selection/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 33 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-mprotect-policy-20261014-preflight.001.csv](proto-mprotect-policy-20261014-preflight.001.csv).
