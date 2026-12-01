# rt-access-selection-20261014-01

Recorded 2026-10-10 from `results/rt-access-selection-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt access selection 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-access-selection-20261014-01/native-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !348, globals: !4914, splitDebugInlining: false, nameTableKind: None)
- `rt-access-selection-20261014-01/native-ir.log.gz`: !4926 = distinct !DICompileUnit(language: DW_LANG_C11, file: !4927, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4928, retainedTypes: !5992, globals: !13587, splitDebugInlining: false, nameTableKind: None)
- `rt-access-selection-20261014-01/native-ir.log.gz`: !13610 = distinct !DICompileUnit(language: DW_LANG_C11, file: !13611, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !13612, retainedTypes: !13672, globals: !13673, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-access-selection-20261014-01/native-ir.log.gz`: module asm ".lto_discard __probestub_x86_fpu_after_save, __probestub_x86_fpu_before_save, __probestub_x86_fpu_copy_dst, __probestub_x86_fpu_dropped, __probestub_x86_fpu_regs_activated, __probestub_x86_fpu_regs_deactivated, __probestub_x86_fpu_xstate_check_failed, __traceiter_x86_fpu_after_save, __traceiter_x86_fpu_before_save, __traceiter_x86_fpu_copy_dst, __traceiter_x86_fpu_dropped, __traceiter_x86_fpu_regs_activated, __traceiter_x86_fpu_regs_deactivated, __traceiter_x86_fpu_xstate_check_failed, __tracepoint_x86_fpu_after_save, __tracepoint_x86_fpu_before_save, __tracepoint_x86_fpu_copy_dst, __tracepoint_x86_fpu_dropped, __tracepo
- `rt-access-selection-20261014-01/native-ir.log.gz`: module asm "\09.long \09__tracepoint_x86_fpu_xstate_check_failed - .\09\09"
- `rt-access-selection-20261014-01/native-ir.log.gz`: module asm "\09 .quad __probestub_x86_fpu_xstate_check_failed"
- `rt-access-selection-20261014-01/selection.json.gz`: [4].subprogram_verdicts[5].subprogram=6
- `rt-access-selection-20261014-01/selection.json.gz`: [4].subprogram_verdicts[5].verdict=admitted
- `rt-access-selection-20261014-01/selection.json.gz`: [4].verdict_cache_key=147bd36fd80e39a2739a14c79543465cc4926df9298c9f200ff57c4181254c85

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 21 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-access-selection-20261014-01.001.csv](rt-access-selection-20261014-01.001.csv).
