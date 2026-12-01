# rt-signal-selection-20261014-01

Recorded 2026-10-10 from `results/rt-signal-selection-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/signal-group-analysis.md](../../archive/experiments/rt-component-runtime/signal-group-analysis.md):

> The existing C++ group selector reads the prepared image and canonical Linux
> IR in place, keeps precisely these bodies and their reachable definitions,
> and applies standard LLVM pruning. Both selected modules are compressed in
> `results/rt-signal-selection-20261014-01/`. The complete canonical IR, BTF and
> kernel image are never copied. The selected source has no outside function
> calls. The configured original pending predicate has no enabled cgroup-freeze
> branch; this test claims no coverage of that configuration.

Recorded command/input/tool observations:

- `rt-signal-selection-20261014-01/native-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)
- `rt-signal-selection-20261014-01/native-ir.log.gz`: !7547 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7548, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7549, retainedTypes: !7994, globals: !15533, splitDebugInlining: false, nameTableKind: None)
- `rt-signal-selection-20261014-01/native-ir.log.gz`: !15538 = distinct !DICompileUnit(language: DW_LANG_C11, file: !15539, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15540, retainedTypes: !23426, globals: !23861, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-signal-selection-20261014-01/native-ir.log.gz`: module asm ".lto_discard __probestub_x86_fpu_after_save, __probestub_x86_fpu_before_save, __probestub_x86_fpu_copy_dst, __probestub_x86_fpu_dropped, __probestub_x86_fpu_regs_activated, __probestub_x86_fpu_regs_deactivated, __probestub_x86_fpu_xstate_check_failed, __traceiter_x86_fpu_after_save, __traceiter_x86_fpu_before_save, __traceiter_x86_fpu_copy_dst, __traceiter_x86_fpu_dropped, __traceiter_x86_fpu_regs_activated, __traceiter_x86_fpu_regs_deactivated, __traceiter_x86_fpu_xstate_check_failed, __tracepoint_x86_fpu_after_save, __tracepoint_x86_fpu_before_save, __tracepoint_x86_fpu_copy_dst, __tracepoint_x86_fpu_dropped, __tracepo
- `rt-signal-selection-20261014-01/native-ir.log.gz`: module asm "\09.long \09__tracepoint_x86_fpu_xstate_check_failed - .\09\09"
- `rt-signal-selection-20261014-01/type-difference-detail.txt.gz`: ebpfos.cursor.result equal=1 caller= provider=
- `rt-signal-selection-20261014-01/type-difference-detail.txt.gz`: ebpfos.integer.result equal=1 caller= provider=
- `rt-signal-selection-20261014-01/after-v1_recalc_sigpending_tsk-type-diagnostic.log.gz`: ebpfos.integer.result equal=1 caller= provider=
- `rt-signal-selection-20261014-01/before-v1_recalc_sigpending_tsk-type.txt.gz`: ebpfos.cursor.result equal=1 caller= provider=
- `rt-signal-selection-20261014-01/before-v1_recalc_sigpending_tsk-type.txt.gz`: ebpfos.integer.result equal=1 caller= provider=

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 42 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-signal-selection-20261014-01.001.csv](rt-signal-selection-20261014-01.001.csv).
