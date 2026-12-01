# proto-devkmsg-latch-20261014-03

Recorded 2026-10-10 from `results/proto-devkmsg-latch-20261014-03`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto devkmsg latch 20261014 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-devkmsg-latch-20261014-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-devkmsg-latch-20261014-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !15, splitDebugInlining: false, nameTableKind: None)
- `proto-devkmsg-latch-20261014-03/ir-16.log.gz`: !43 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-devkmsg-latch-20261014-03/selection.json.gz`: per_function.failure_cause=loop_bound: infinite loop detected at insn #
- `proto-devkmsg-latch-20261014-03/selection.json.gz`: per_function.failure_owner=U
- `proto-devkmsg-latch-20261014-03/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-devkmsg-latch-20261014-03/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-devkmsg-latch-20261014-03/ir-16.log.gz`: !3 = !DIFile(filename: "/workspaces/repository/results/proto-devkmsg-latch-20261014-03/work/sources/devkmsg-latch-verified-steps/reader.bpf.c", directory: "/workspaces/repository", checksumkind: CSK_MD5, checksum: "a2c9668c35091e6f62a59064511b5321")
- `proto-devkmsg-latch-20261014-03/selection.json.gz`: per_function.own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 82 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-devkmsg-latch-20261014-03.001.csv](proto-devkmsg-latch-20261014-03.001.csv).
