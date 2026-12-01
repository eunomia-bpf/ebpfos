# proto-may-goto-live-20261015-02.tar.gz

Recorded 2026-10-10 from `results/proto-may-goto-live-20261015-02.tar.gz`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto may goto live 20261015 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-may-goto-live-20261015-02/ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-may-goto-live-20261015-02/ir.log.gz`: !66 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-may-goto-live-20261015-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-may-goto-live-20261015-02/failure.log.gz`: AssertionError: native
- `proto-may-goto-live-20261015-02/native/control.log.gz`: libbpf: prog 'exit_strcmp': BPF program load failed: -EACCES
- `proto-may-goto-live-20261015-02/shape-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/may-goto-live-loops/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-may-goto-live-20261015-02/native-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-may-goto-live-20261015-02/native-serial.log.gz`: PROTO_RESULTS_END
- `proto-may-goto-live-20261015-02/native/verifier.log.gz`: R6 invalid mem access 'mem_or_null'
- `proto-may-goto-live-20261015-02/native/verifier.log.gz`: stack depth 56+8
- `proto-may-goto-live-20261015-02/native/verifier.log.gz`: processed 221 insns (limit 1000000) max_states_per_insn 1 total_states 11 peak_states 12 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-may-goto-live-20261015-02.tar.gz.001.csv](proto-may-goto-live-20261015-02.tar.gz.001.csv).
