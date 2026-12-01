# proto-trace-event-next-20261013-03

Recorded 2026-10-10 from `results/proto-trace-event-next-20261013-03`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/trace-event-next-verified-steps/analysis.md](../../../experiments/proto/archive/loops/trace-event-next-verified-steps/analysis.md):

> Raw **`results/proto-trace-event-next-20261013-02/`** then passes the native
> pair and 12,576 compiled comparisons. Review finds that the rejected unsplit
> control stores completion phase 3 although its dispatch expects phase 2;
> that form never executes. Correcting this diagnostic constant and repeating
> both guests yields the final committed evidence in
> **`results/proto-trace-event-next-20261013-03/`**. The admitted forms and
> their traces are unchanged. All attempts.

Recorded command/input/tool observations:

- `proto-trace-event-next-20261013-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-trace-event-next-20261013-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-trace-event-next-20261013-03/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-trace-event-next-20261013-03/selection.json.gz`: per_function.failure_cause=loop_bound: infinite loop detected at insn #
- `proto-trace-event-next-20261013-03/selection.json.gz`: per_function.failure_owner=U
- `proto-trace-event-next-20261013-03/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-trace-event-next-20261013-03/work/sources/trace-event-next-verified-steps/control.cpp", "/workspaces/repository/results/proto-trace-event-next-20261013-03/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-trace-event-next-20261013-03/work/control"], "rc": 0}
- `proto-trace-event-next-20261013-03/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-trace-event-next-20261013-03/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-trace-event-next-20261013-03/native/kernel.log.gz`: [    1.495854] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-trace-event-next-20261013-03/native/kernel.log.gz`: [    1.499295] busybox (69) used greatest stack depth: 13808 bytes left
- `proto-trace-event-next-20261013-03/native/kernel.log.gz`: [    1.804478] control (75) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-trace-event-next-20261013-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-event-next-20261013-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-event-next-20261013-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-trace-event-next-20261013-03.001.csv](proto-trace-event-next-20261013-03.001.csv).
