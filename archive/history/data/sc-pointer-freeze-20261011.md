# sc-pointer-freeze-20261011

Recorded 2026-10-10 from `results/sc-pointer-freeze-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc pointer freeze 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-pointer-freeze-20261011/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-pointer-freeze-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-pointer-freeze-20261011/static-controls/registration-base-lowered.bc -disable-output
- `sc-pointer-freeze-20261011/static-controls/registration-registration_atomic_tp-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-pointer-freeze-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-pointer-freeze-20261011/static-controls/registration-registration_atomic_tp-lowered.bc -disable-output
- `sc-pointer-freeze-20261011/static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-pointer-freeze-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-pointer-freeze-20261011/static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-pointer-freeze-20261011/static-controls/registration-base-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-pointer-freeze-20261011/static-controls/registration-registration_atomic_tp-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-pointer-freeze-20261011/control-candidate-final.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-pointer-freeze-20261011/control-candidate-final.log`: Lazy source definitions retain missing producer effects until their bodies are materialized: pass
- `sc-pointer-freeze-20261011/control-candidate-final.log`: Complete duplicate callback record graphs match across IDs and repeated arguments; changed fields, names, anonymous roots, qualifiers and declaration tags refuse: pass
- `sc-pointer-freeze-20261011/static-controls/registration-registration_unknown_store-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-pointer-freeze-20261011/static-controls/registration-registration_unknown_store-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-pointer-freeze-20261011/plugin.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-pointer-freeze-20261011/static-controls/registration-registration_unknown_store-lowered.bc -disable-output
- `sc-pointer-freeze-20261011/static-controls/registration-registration_unknown_store-selection.log`: #9 0x000071ddd688a6c8 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,021 regular files and read 100 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-pointer-freeze-20261011.001.csv](sc-pointer-freeze-20261011.001.csv), [sc-pointer-freeze-20261011.002.csv](sc-pointer-freeze-20261011.002.csv), [sc-pointer-freeze-20261011.003.csv](sc-pointer-freeze-20261011.003.csv), [sc-pointer-freeze-20261011.004.csv](sc-pointer-freeze-20261011.004.csv), [sc-pointer-freeze-20261011.005.csv](sc-pointer-freeze-20261011.005.csv).
