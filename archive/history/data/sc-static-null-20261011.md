# sc-static-null-20261011

Recorded 2026-10-10 from `results/sc-static-null-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc static null 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-static-null-20261011/candidate-static-v2/__SCK__null_read-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/candidate-static-v2/null-lowered.bc -disable-output
- `sc-static-null-20261011/candidate-static-v2/__SCK__nonnull_void-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/candidate-static-v2/null-lowered.bc -disable-output
- `sc-static-null-20261011/candidate-static-v2/__SCK__null_open-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/candidate-static-v2/null-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-static-null-20261011/final-indirect.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-static-null-20261011/candidate-static.log`: KeyError: '__SCK__nonnull_void'
- `sc-static-null-20261011/final-indirect.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-static-null-20261011/final-indirect.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-static-null-20261011/final-indirect.log`: record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1
- `sc-static-null-20261011/final-static/registration-registration_unknown_store-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-static-null-20261011/final-static/registration-registration_unknown_store-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-static-null-20261011/plugin-final.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-static-null-20261011/final-static/registration-registration_unknown_store-lowered.bc -disable-output
- `sc-static-null-20261011/final-static/registration-registration_unknown_store-selection.log`: #9 0x00007368f7802bf4 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 696 regular files and read 205 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-static-null-20261011/apic.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-static-null-20261011.001.csv](sc-static-null-20261011.001.csv), [sc-static-null-20261011.002.csv](sc-static-null-20261011.002.csv), [sc-static-null-20261011.003.csv](sc-static-null-20261011.003.csv), [sc-static-null-20261011.004.csv](sc-static-null-20261011.004.csv), [sc-static-null-20261011.005.csv](sc-static-null-20261011.005.csv), [sc-static-null-20261011.006.csv](sc-static-null-20261011.006.csv), [sc-static-null-20261011.007.csv](sc-static-null-20261011.007.csv), [sc-static-null-20261011.008.csv](sc-static-null-20261011.008.csv).
