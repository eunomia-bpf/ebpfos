# proto-may-goto-live-20261015-03.tar.gz

Recorded 2026-10-10 from `results/proto-may-goto-live-20261015-03.tar.gz`. Run date 2026-10-15 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/tracing-btf-without-ftrace-site.md](../../../docs/lessons/tracing-btf-without-ftrace-site.md):

> The stock may_goto prototype repeats all-four fexit EBUSY after successful load on the existing diagnostic image. Paired kprobe/kretprobe links succeed without changing that image: x86 di/si/dx capture source arguments and ax supplies the original result, keyed by thread and function. Three actually exercised loops then match10,568 workload results; an admitted fourth candidate with zero calls gets no execution credit. Failed links, the initial missing /bin/sh launcher, and both final boots remain compressed under `results/proto-may-goto-live-20261015-03/` through `-08/`, with adjacent attempt/workload/stress CSVs. This observation route is not a substitute for a general entry ABI or a kernel replacement result.

Recorded command/input/tool observations:

- `proto-may-goto-live-20261015-03/ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-may-goto-live-20261015-03/ir.log.gz`: !66 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-may-goto-live-20261015-03/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-may-goto-live-20261015-03/failure.log.gz`: AssertionError: native
- `proto-may-goto-live-20261015-03/native/control.log.gz`: libbpf: prog 'exit_strcmp': failed to attach: -EBUSY
- `proto-may-goto-live-20261015-03/shape-build.log.gz`: /workspaces/repository/experiments/proto/archive/loops/may-goto-live-loops/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-may-goto-live-20261015-03/native-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-may-goto-live-20261015-03/native-serial.log.gz`: PROTO_RESULTS_END
- `proto-may-goto-live-20261015-03/native/control.log.gz`: libbpf: prog 'exit_sysfs_streq': failed to attach: -EBUSY
- `proto-may-goto-live-20261015-03/native/verifier.log.gz`: stack depth 88+8
- `proto-may-goto-live-20261015-03/native/verifier.log.gz`: processed 467 insns (limit 1000000) max_states_per_insn 1 total_states 27 peak_states 27 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-may-goto-live-20261015-03.tar.gz.001.csv](proto-may-goto-live-20261015-03.tar.gz.001.csv).
