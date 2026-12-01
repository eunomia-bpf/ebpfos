# rt-protection-selection-20261014-01

Recorded 2026-10-10 from `results/rt-protection-selection-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/protection-group-analysis.md](../../archive/experiments/rt-component-runtime/protection-group-analysis.md):

> - `results/rt-protection-selection-20261014-01/`: selecting only the two roots
>   leaves `vma_fs_can_writeback` as an unresolved import. No guest execution.
>   The next selection includes all three original members and retains globals.
> - `results/rt-protection-selection-20261014-02/`: closed selection and header
>   probe; a host C check rejects assigning an integer to `vma_flags_t`.
>   The fixture uses its real `__vma_flags[0]` word. This does not change the
>   original const `vm_flags` source declaration or function write contracts.
> - `results/rt-protection-group-20261014-01/`: a stale copied fixture type list
>   requests a nonexistent `protection_struct`; host header generation refuses
>   before any guest. The final runner names all seven actual source records.
> - `results/rt-protection-group-20261014-02/`: separate KVM histories match 144
>   requests and all switching/rollback controls. The independent model covers
>   three positive nested write-notify decisions, but all direct predicate
>   returns are false. This coverage gap leads to valid original-table seeds
>   in addition to arbitrary-bit seeds. The initial failed fixture declaration
>   and corrected source are both retained; the corrected C was captured before
>   the runner compiled its entries. A reporting assertion initially expected
>   an independent receipt for the private helper; the actual log verifies it
>   in caller context, so the report requires the two real global-root receipts.
> - `results/rt-protection-group-20261014-03/`: final separate pair, including
>   both direct predicate results and complete independent reconstru [context excerpt ends]

Recorded command/input/tool observations:

- `rt-protection-selection-20261014-01/native-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !66, globals: !72, splitDebugInlining: false, nameTableKind: None)
- `rt-protection-selection-20261014-01/native-ir.log.gz`: !85 = distinct !DICompileUnit(language: DW_LANG_C11, file: !86, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !87, retainedTypes: !594, globals: !5025, splitDebugInlining: false, nameTableKind: None)
- `rt-protection-selection-20261014-01/native-ir.log.gz`: !5027 = distinct !DICompileUnit(language: DW_LANG_C11, file: !5028, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !5029, retainedTypes: !5789, globals: !11821, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-protection-selection-20261014-01/native-ir.log.gz`: module asm ".lto_discard __probestub_x86_fpu_after_save, __probestub_x86_fpu_before_save, __probestub_x86_fpu_copy_dst, __probestub_x86_fpu_dropped, __probestub_x86_fpu_regs_activated, __probestub_x86_fpu_regs_deactivated, __probestub_x86_fpu_xstate_check_failed, __traceiter_x86_fpu_after_save, __traceiter_x86_fpu_before_save, __traceiter_x86_fpu_copy_dst, __traceiter_x86_fpu_dropped, __traceiter_x86_fpu_regs_activated, __traceiter_x86_fpu_regs_deactivated, __traceiter_x86_fpu_xstate_check_failed, __tracepoint_x86_fpu_after_save, __tracepoint_x86_fpu_before_save, __tracepoint_x86_fpu_copy_dst, __tracepoint_x86_fpu_dropped, __tracepo
- `rt-protection-selection-20261014-01/native-ir.log.gz`: module asm "\09.long \09__tracepoint_x86_fpu_xstate_check_failed - .\09\09"
- `rt-protection-selection-20261014-01/native-ir.log.gz`: module asm "\09 .quad __probestub_x86_fpu_xstate_check_failed"
- `rt-protection-selection-20261014-01/selection.json.gz`: [1].subprogram_verdicts[5].subprogram=6
- `rt-protection-selection-20261014-01/selection.json.gz`: [1].subprogram_verdicts[5].verdict=admitted
- `rt-protection-selection-20261014-01/selection.json.gz`: [1].verdict_cache_key=3277b124cd90e819760b287981a04061fd278d07050f4598ea48cd1201a5252b

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-protection-selection-20261014-01.001.csv](rt-protection-selection-20261014-01.001.csv).
