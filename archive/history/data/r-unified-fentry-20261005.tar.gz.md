# r-unified-fentry-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-fentry-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 10,915,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/UNIFIED.md](../../../docs/history/runtime-before-end-state/UNIFIED.md):

> Raw: `results/r-unified-fentry-20261005/` (large completed diagnostic logs
> are compressed individually as `.log.gz`); reused IR/object work:
> `.build/r-f696-route/unified/`. Six host orchestration tests pass, including a
> native `-pg -mfentry` fixture that reproduces `MCInst 26` before lowering and
> emits an object through the corrected sequence. The intermediate order-only
> attempt was stopped after finding the fentry cause and is explicitly marked
> incomplete at `results/r-unified-lowering-order-20261005/INCOMPLETE.md`.

Recorded command/input/tool observations:

- `r-unified-fentry-20261005/6591-4.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/callback-entry/indirect.so -passes=ebpfos-indirect-dispatch,verify -mtriple=bpf /workspaces/repository/.build/r-f696-route/unified/functions/6591/3.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/6591/4.bc
- `r-unified-fentry-20261005/3191-4.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/callback-entry/indirect.so -passes=ebpfos-indirect-dispatch,verify -mtriple=bpf /workspaces/repository/.build/r-f696-route/unified/functions/3191/3.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/3191/4.bc
- `r-unified-fentry-20261005/11142-4.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/callback-entry/indirect.so -passes=ebpfos-indirect-dispatch,verify -mtriple=bpf /workspaces/repository/.build/r-f696-route/unified/functions/11142/3.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/11142/4.bc

Observed results (source statements, including failed attempts):

- `r-unified-fentry-20261005/6591-4.log`: LLVM ERROR: indirect fault entry must return integer status
- `r-unified-fentry-20261005/3191-4.log`: LLVM ERROR: indirect fault entry must return integer status
- `r-unified-fentry-20261005/6591-4.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/callback-entry/indirect.so -passes=ebpfos-indirect-dispatch,verify -mtriple=bpf /workspaces/repository/.build/r-f696-route/unified/functions/6591/3.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/6591/4.bc
- `r-unified-fentry-20261005/6591-4.log`: #9 0x000074a7497f45fe (anonymous namespace)::propagateFaults(llvm::Module&) pass.cpp:0:0
- `r-unified-fentry-20261005/5047-4.log`: #11 0x0000785851dfb094 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Dispatch, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `r-unified-fentry-20261005/11399-codegen.log`: error: kernel-src/mm/util.c:581:9: in function vm_mmap_pgoff void (ptr): 0x5fa7206dab90: i64 = GlobalAddress<ptr @do_mmap> 0, kernel-src/mm/util.c:581:9 too many arguments
- `r-unified-fentry-20261005/12573-entry.json`: __free_slab.error=native_btf_function_count_0

The extract contains 52,391 observation/field/table rows from 1034 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14,837 regular files and read 7,939 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-fentry-20261005.tar.gz.001.csv](r-unified-fentry-20261005.tar.gz.001.csv), [r-unified-fentry-20261005.tar.gz.002.csv](r-unified-fentry-20261005.tar.gz.002.csv), [r-unified-fentry-20261005.tar.gz.003.csv](r-unified-fentry-20261005.tar.gz.003.csv), [r-unified-fentry-20261005.tar.gz.004.csv](r-unified-fentry-20261005.tar.gz.004.csv), [r-unified-fentry-20261005.tar.gz.005.csv](r-unified-fentry-20261005.tar.gz.005.csv), [r-unified-fentry-20261005.tar.gz.006.csv](r-unified-fentry-20261005.tar.gz.006.csv), [r-unified-fentry-20261005.tar.gz.007.csv](r-unified-fentry-20261005.tar.gz.007.csv), [r-unified-fentry-20261005.tar.gz.008.csv](r-unified-fentry-20261005.tar.gz.008.csv), [r-unified-fentry-20261005.tar.gz.009.csv](r-unified-fentry-20261005.tar.gz.009.csv).
