# sc-static-null-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-static-null-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/STATIC-NULL-STATES-20261012.md](../../archive/experiments/sc-static-calls/STATIC-NULL-STATES-20261012.md):

> The old compiler fails the new void-NULL control. The first candidate's NULL
> metadata shortcut accepted an outside target; the repaired publisher applies
> the existing membership check to NULL too. Non-void, open and non-nullable
> NULL selections refuse. An unused trampoline declaration initially vanished
> from the control IR; an actual caller repairs that control.
>
> Key CSV. Frozen inputs, failures, corrected
> controls and scoped source query: `results/sc-static-null-20261011.tar.gz`.
> No full-image batch, canonical copy or guest is launched.

Recorded command/input/tool observations:

- `sc-static-null-20261011/candidate-static-v2/__SCK__nonnull_void-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/candidate-static-v2/null-lowered.bc -disable-output
- `sc-static-null-20261011/candidate-static-v2/__SCK__null_open-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/candidate-static-v2/null-lowered.bc -disable-output
- `sc-static-null-20261011/candidate-static-v2/__SCK__null_read-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/candidate-static-v2/null-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-static-null-20261011/candidate-static-v2/__SCK__nonnull_void-null-rejection.log`: LLVM ERROR: binding selection is not a defined permitted target
- `sc-static-null-20261011/candidate-static-v2/__SCK__null_open-null-rejection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-static-null-20261011/candidate-static-v2/__SCK__nonnull_void-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/candidate-static-v2/null-lowered.bc -disable-output
- `sc-static-null-20261011/candidate-static-v2/__SCK__nonnull_void-null-rejection.log`: #9 0x00007931885a819d llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-static-null-20261011/wk-losses.json`: [13].verdict=not_checked
- `sc-static-null-20261011/wk-losses.json`: [14].verdict=rejected
- `sc-static-null-20261011/wk-losses.json`: [15].verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 712 regular files and read 214 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-static-null-20261011/apic.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-static-null-20261011.tar.gz.001.csv](sc-static-null-20261011.tar.gz.001.csv), [sc-static-null-20261011.tar.gz.002.csv](sc-static-null-20261011.tar.gz.002.csv), [sc-static-null-20261011.tar.gz.003.csv](sc-static-null-20261011.tar.gz.003.csv), [sc-static-null-20261011.tar.gz.004.csv](sc-static-null-20261011.tar.gz.004.csv), [sc-static-null-20261011.tar.gz.005.csv](sc-static-null-20261011.tar.gz.005.csv), [sc-static-null-20261011.tar.gz.006.csv](sc-static-null-20261011.tar.gz.006.csv), [sc-static-null-20261011.tar.gz.007.csv](sc-static-null-20261011.tar.gz.007.csv), [sc-static-null-20261011.tar.gz.008.csv](sc-static-null-20261011.tar.gz.008.csv).
