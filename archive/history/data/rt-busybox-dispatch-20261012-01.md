# rt-busybox-dispatch-20261012-01

Recorded 2026-10-10 from `results/rt-busybox-dispatch-20261012-01`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/vm-dispatch-analysis.md](../../archive/experiments/rt-component-runtime/vm-dispatch-analysis.md):

> The product API takes five arguments, including a typed immutable entry
> description containing acceptance and context kind. It checks closed admission,
> the accepted identity and waiting state before mutating either operation or
> execution record. The private reservation helper is shared with existing
> entry operations, preserving slot overflow and busy refusal. A successful
> transaction records a pending segment and a distinct writer claimant token;
> the entry retains that token and its protected segment incarnation through
> source execution and completion. Ordinary source calls do not use this policy.
> The owner supplies stable, nonoverlapping inventory/record/binding storage,
> valid context, executable references and complete membership. The API supplies
> none of those missing kernel-wide integrations.
>
> Raw evidence is `results/rt-busybox-dispatch-20261012-01/` through `-04/`:
>
> - `01`: original dispatch behavior, both real guests reproduce seven wrong
>   operations. Full state/dispatch tables match across native/eBPF despite the
>   expected ownership failures.
> - `02`: native repaired behavior passes. The compiled load returns ENOSPC
>   with exactly 33,554,431 worker-log bytes, ending at 491,900 processed
>   instructions. Named successes and that count are not executable admission.
> - `03`: the identical complete BPF object admits with compact worker logging.
>   The controller also captures the acceptance before starting its thread,
>   avoiding reads of the parent's mutable observation copy. All seven stale
>   entries refuse and the complete differential passes.
> - `04`: ordinary `--arriva [context excerpt ends]

Recorded command/input/tool observations:

- `rt-busybox-dispatch-20261012-01/v2-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-dispatch-20261012-01/v2-ir.log.gz`: !7547 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7548, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7549, retainedTypes: !7994, globals: !15533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-dispatch-20261012-01/v2-ir.log.gz`: !15538 = distinct !DICompileUnit(language: DW_LANG_C11, file: !15539, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !15540, retainedTypes: !23426, globals: !23861, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-busybox-dispatch-20261012-01/segment-v1-native-preprocess.log.gz`: extern void __stack_chk_fail(void);
- `rt-busybox-dispatch-20261012-01/segment-v1-native-preprocess.log.gz`: ___GFP_RETRY_MAYFAIL_BIT,
- `rt-busybox-dispatch-20261012-01/storage-native.log.gz`: /workspaces/repository/.build/u-cpu-image-172/source/arch/x86/include/asm/alternative.h:145:74: warning: expression result unused [-Wunused-value]
- `rt-busybox-dispatch-20261012-01/storage-native.log.gz`: /workspaces/repository/.build/u-cpu-image-172/source/include/linux/jump_label.h:276:154: warning: expression result unused [-Wunused-value]
- `rt-busybox-dispatch-20261012-01/storage-native.log.gz`: /workspaces/repository/.build/u-cpu-image-172/source/include/linux/jump_label.h:292:154: warning: expression result unused [-Wunused-value]
- `rt-busybox-dispatch-20261012-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `rt-busybox-dispatch-20261012-01/native/control.log.gz`: request,stage,slot,result,binding,closed,holders,version,first,second,total,exec,stack,data,calls
- `rt-busybox-dispatch-20261012-01/native/control.log.gz`: RESULT requests=128 source_calls=336 switches=8 denied=8 failures=21

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 191 regular files and read 125 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-dispatch-20261012-01/compiled/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-dispatch-20261012-01/compiled/arrivals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-dispatch-20261012-01/compiled/dispatch.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-dispatch-20261012-01/native/effects.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-dispatch-20261012-01/native/arrivals.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-dispatch-20261012-01/native/dispatch.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-busybox-dispatch-20261012-01.001.csv](rt-busybox-dispatch-20261012-01.001.csv), [rt-busybox-dispatch-20261012-01.002.csv](rt-busybox-dispatch-20261012-01.002.csv).
