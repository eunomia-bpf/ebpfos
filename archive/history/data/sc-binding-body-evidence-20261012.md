# sc-binding-body-evidence-20261012

Recorded 2026-10-10 from `results/sc-binding-body-evidence-20261012`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/BINDING-BODY-EVIDENCE-20261012.md](../../archive/experiments/sc-static-calls/BINDING-BODY-EVIDENCE-20261012.md):

> APIC targets remain open on update/writer obligations. WK's current counts
> are unchanged; this is an acceptance-boundary repair, not APIC dispatch or
> whole-image admission. CSV.
> Raw: `results/sc-binding-body-evidence-20261012/` (gzip outputs and sources).
> Only existing generic controls ran; no canonical IR/BTF/image was copied.
> The first runner overwrote its census report with command metadata; the failed
> reader and attempt remain under `failed-first/`. Distinct command filenames
> repair that collision before the successful comparison.

Recorded command/input/tool observations:

- `sc-binding-body-evidence-20261012/static-controls/module-hidden-selection.log.gz`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-binding-body-evidence/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-binding-body-evidence-20261012/static-controls/module-hidden-key.bc -disable-output
- `sc-binding-body-evidence-20261012/static-controls/registration-registration_erased_probe_store-selection.log.gz`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-binding-body-evidence/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-binding-body-evidence-20261012/static-controls/registration-registration_erased_probe_store-lowered.bc -disable-output
- `sc-binding-body-evidence-20261012/static-controls/registration-registration_const_objects-selection.log.gz`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-binding-body-evidence/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-binding-body-evidence-20261012/static-controls/registration-registration_const_objects-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-binding-body-evidence-20261012/static-controls/module-hidden-selection.log.gz`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-binding-body-evidence-20261012/static-controls/registration-registration_erased_probe_store-selection.log.gz`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-binding-body-evidence-20261012/static-controls.log.gz`: Void static NULL compiles as a no-op state; arguments, source NULL and binding identity survive republishing; non-void/open/non-nullable NULL selections refuse: pass
- `sc-binding-body-evidence-20261012/static-controls.log.gz`: M2 graph retains both dependencies and an open target edge; product closure extraction: pass
- `sc-binding-body-evidence-20261012/static-controls.log.gz`: Typed lowering, permitted target selection, unpermitted/open refusals: pass
- `sc-binding-body-evidence-20261012/static-controls/registration-registration_class_copy-selection.log.gz`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-binding-body-evidence/bindings.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-binding-body-evidence-20261012/static-controls/registration-registration_class_copy-lowered.bc -disable-output
- `sc-binding-body-evidence-20261012/static-controls/registration-registration_class_copy-selection.log.gz`: #9 0x00007e729c3b6796 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-binding-body-evidence-20261012/failed-first/failed-reader.log.gz`: KeyError: 'call_graph'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 278 regular files and read 146 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-binding-body-evidence-20261012.001.csv](sc-binding-body-evidence-20261012.001.csv), [sc-binding-body-evidence-20261012.002.csv](sc-binding-body-evidence-20261012.002.csv), [sc-binding-body-evidence-20261012.003.csv](sc-binding-body-evidence-20261012.003.csv), [sc-binding-body-evidence-20261012.004.csv](sc-binding-body-evidence-20261012.004.csv), [sc-binding-body-evidence-20261012.005.csv](sc-binding-body-evidence-20261012.005.csv).
