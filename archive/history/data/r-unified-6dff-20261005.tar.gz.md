# r-unified-6dff-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-6dff-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 27,766,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Baseline: completed R `results/r-unified-6dff-20261005`, 994 executed roots,
> LLVM 18.1.3, source `6dffecb30`. The same native image and frozen C++ recipe
> are used. Only the dynamic-operand argument in the memory-MOV lowering
> changes. All 18 eligible source units are rebuilt through the actual cut,
> entry, publish, lowering and codegen order. The 751 previous objects are
> retained verbatim and all emitted objects are attempted in the stock guest.
> Every admitted object is then loaded and bound together in a second guest.

Recorded command/input/tool observations:

- `r-unified-6dff-20261005/4346-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-6dff-route/unified/functions/4346/10.bc -o /workspaces/repository/.build/r-6dff-route/unified/objects/4346.o
- `r-unified-6dff-20261005/4532-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-6dff-route/unified/functions/4532/10.bc -o /workspaces/repository/.build/r-6dff-route/unified/objects/4532.o
- `r-unified-6dff-20261005/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 16:46:42 UTC 2026

Observed results (source statements, including failed attempts):

- `r-unified-6dff-20261005/4629-codegen.log.gz`: error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/sched/build_policy.c:0:0: in function __SCT__tp_func_irq_matrix_offline void (ptr, ptr, ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `r-unified-6dff-20261005/4629-codegen.log.gz`: error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/sched/build_policy.c:0:0: in function __SCT__tp_func_pelt_hw_tp void (ptr, ptr, ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `r-unified-6dff-20261005/4629-codegen.log.gz`: error: /workspaces/repository/.build/m2-canonical-de109/kernel-src/kernel/sched/build_policy.c:0:0: in function __SCT__tp_func_irq_matrix_online void (ptr, ptr, ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `r-unified-6dff-20261005/12106-entry.json`: vm_stat_account.source_calling_convention=0
- `r-unified-6dff-20261005.tar.gz:artifact-counts`: regular_files=31342
- `r-unified-6dff-20261005.tar.gz:artifact-counts`: member_bytes=77218214

The extract contains 161,644 observation/field/table rows from 1773 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 31,342 regular files and read 16,565 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-unified-6dff-20261005.tar.gz.001.csv](r-unified-6dff-20261005.tar.gz.001.csv), [r-unified-6dff-20261005.tar.gz.002.csv](r-unified-6dff-20261005.tar.gz.002.csv), [r-unified-6dff-20261005.tar.gz.003.csv](r-unified-6dff-20261005.tar.gz.003.csv), [r-unified-6dff-20261005.tar.gz.004.csv](r-unified-6dff-20261005.tar.gz.004.csv), [r-unified-6dff-20261005.tar.gz.005.csv](r-unified-6dff-20261005.tar.gz.005.csv), [r-unified-6dff-20261005.tar.gz.006.csv](r-unified-6dff-20261005.tar.gz.006.csv), [r-unified-6dff-20261005.tar.gz.007.csv](r-unified-6dff-20261005.tar.gz.007.csv), [r-unified-6dff-20261005.tar.gz.008.csv](r-unified-6dff-20261005.tar.gz.008.csv), [r-unified-6dff-20261005.tar.gz.009.csv](r-unified-6dff-20261005.tar.gz.009.csv), [r-unified-6dff-20261005.tar.gz.010.csv](r-unified-6dff-20261005.tar.gz.010.csv), [r-unified-6dff-20261005.tar.gz.011.csv](r-unified-6dff-20261005.tar.gz.011.csv), [r-unified-6dff-20261005.tar.gz.012.csv](r-unified-6dff-20261005.tar.gz.012.csv), [r-unified-6dff-20261005.tar.gz.013.csv](r-unified-6dff-20261005.tar.gz.013.csv), [r-unified-6dff-20261005.tar.gz.014.csv](r-unified-6dff-20261005.tar.gz.014.csv), [r-unified-6dff-20261005.tar.gz.015.csv](r-unified-6dff-20261005.tar.gz.015.csv), [r-unified-6dff-20261005.tar.gz.016.csv](r-unified-6dff-20261005.tar.gz.016.csv), [r-unified-6dff-20261005.tar.gz.017.csv](r-unified-6dff-20261005.tar.gz.017.csv), [r-unified-6dff-20261005.tar.gz.018.csv](r-unified-6dff-20261005.tar.gz.018.csv), [r-unified-6dff-20261005.tar.gz.019.csv](r-unified-6dff-20261005.tar.gz.019.csv), [r-unified-6dff-20261005.tar.gz.020.csv](r-unified-6dff-20261005.tar.gz.020.csv).
