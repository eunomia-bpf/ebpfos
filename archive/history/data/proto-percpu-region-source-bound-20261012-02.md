# proto-percpu-region-source-bound-20261012-02

Recorded 2026-10-10 from `results/proto-percpu-region-source-bound-20261012-02`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is proto percpu region source bound 20261012 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `proto-percpu-region-source-bound-20261012-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-percpu-region-source-bound-20261012-02/ir-0.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-region-source-bound-20261012-02/ir-0.log.gz`: !35 = distinct !DICompileUnit(language: DW_LANG_C11, file: !36, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-percpu-region-source-bound-20261012-02/ir-0.log.gz`: !391 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !392}
- `proto-percpu-region-source-bound-20261012-02/ir-0.log.gz`: !1192 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1193}
- `proto-percpu-region-source-bound-20261012-02/ir-0.log.gz`: br i1 %0, label %invalid.record, label %dispatch, !dbg !7898
- `proto-percpu-region-source-bound-20261012-02/ir-0.log.gz`: invalid.record:                                   ; preds = %dispatch, %record.guard
- `proto-percpu-region-source-bound-20261012-02/ir-0.log.gz`: switch i64 %87, label %invalid.record [
- `proto-percpu-region-source-bound-20261012-02/native/kernel.log.gz`: [    2.072603] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-percpu-region-source-bound-20261012-02/native/kernel.log.gz`: [    2.084418] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-percpu-region-source-bound-20261012-02/native/kernel.log.gz`: [    2.232477] control (75) used greatest stack depth: 12632 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 94 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-percpu-region-source-bound-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-percpu-region-source-bound-20261012-02.001.csv](proto-percpu-region-source-bound-20261012-02.001.csv).
