# r-unified-native-abi-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-native-abi-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 11,251,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The newer native-ABI host inspection retained in
> `results/r-unified-native-abi-20261005/entries.json` reports 991 entries ready;
> failures are missing BTF 18, argument count 16, parameter type 4 and return
> type 2. This inspection does not establish build/admission/execution counts;
> the producer later replaced `summary.json` with its full compiler result.
> S's separate slot benchmark has no canonical BusyBox cohort result and is not promoted.

Recorded command/input/tool observations:

- `r-unified-native-abi-20261005/4094-1.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/callback-entry/indirect.so -passes=ebpfos-indirect-dispatch,verify -mtriple=bpf /workspaces/repository/.build/r-f696-route/unified/functions/4094/0.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/4094/1.bc
- `r-unified-native-abi-20261005/4482-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-f696-route/unified/functions/4482/2.bc -o /workspaces/repository/.build/r-f696-route/unified/objects/4482.o
- `r-unified-native-abi-20261005/3001-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-f696-route/unified/functions/3001/2.bc -o /workspaces/repository/.build/r-f696-route/unified/objects/3001.o

Observed results (source statements, including failed attempts):

- `r-unified-native-abi-20261005/4094-1.log`: LLVM ERROR: indirect fault entry must return integer status
- `r-unified-native-abi-20261005/4482-codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-unified-native-abi-20261005/4094-1.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-f696-route/callback-entry/indirect.so -passes=ebpfos-indirect-dispatch,verify -mtriple=bpf /workspaces/repository/.build/r-f696-route/unified/functions/4094/0.bc -o /workspaces/repository/.build/r-f696-route/unified/functions/4094/1.bc
- `r-unified-native-abi-20261005/4094-1.log`: #9 0x00007b1e1ceff5fe (anonymous namespace)::propagateFaults(llvm::Module&) pass.cpp:0:0
- `r-unified-native-abi-20261005/14119-1.log`: #9 0x00007a0c75bf75fe (anonymous namespace)::propagateFaults(llvm::Module&) pass.cpp:0:0
- `r-unified-native-abi-20261005/14119-1.log`: #10 0x00007a0c75bf477e (anonymous namespace)::Dispatch::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `r-unified-native-abi-20261005/14119-1.log`: #11 0x00007a0c75bf1094 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Dispatch, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0

The extract contains 63,517 observation/field/table rows from 1035 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,935 regular files and read 4,988 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-native-abi-20261005.tar.gz.001.csv](r-unified-native-abi-20261005.tar.gz.001.csv), [r-unified-native-abi-20261005.tar.gz.002.csv](r-unified-native-abi-20261005.tar.gz.002.csv), [r-unified-native-abi-20261005.tar.gz.003.csv](r-unified-native-abi-20261005.tar.gz.003.csv), [r-unified-native-abi-20261005.tar.gz.004.csv](r-unified-native-abi-20261005.tar.gz.004.csv), [r-unified-native-abi-20261005.tar.gz.005.csv](r-unified-native-abi-20261005.tar.gz.005.csv), [r-unified-native-abi-20261005.tar.gz.006.csv](r-unified-native-abi-20261005.tar.gz.006.csv), [r-unified-native-abi-20261005.tar.gz.007.csv](r-unified-native-abi-20261005.tar.gz.007.csv), [r-unified-native-abi-20261005.tar.gz.008.csv](r-unified-native-abi-20261005.tar.gz.008.csv), [r-unified-native-abi-20261005.tar.gz.009.csv](r-unified-native-abi-20261005.tar.gz.009.csv), [r-unified-native-abi-20261005.tar.gz.010.csv](r-unified-native-abi-20261005.tar.gz.010.csv).
