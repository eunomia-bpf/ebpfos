# sc-callback-assembly-20261012

Recorded 2026-10-10 from `results/sc-callback-assembly-20261012`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc callback assembly 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-callback-assembly-20261012/static-controls/__SCK__null_read-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-callback-assembly-20261012/candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-callback-assembly-20261012/static-controls/null-lowered.bc -disable-output
- `sc-callback-assembly-20261012/static-controls/module-hidden-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-callback-assembly-20261012/candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-callback-assembly-20261012/static-controls/module-hidden-key.bc -disable-output
- `sc-callback-assembly-20261012/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-callback-assembly-20261012/candidate.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-callback-assembly-20261012/static-controls/registration-base-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-callback-assembly-20261012/candidate-test.log`: KeyError: 'mutable_callback_table'
- `sc-callback-assembly-20261012/before-corrected-test.log`: AssertionError: ('module', {'btf_variable': 111, 'closed': True, 'encoded': True, 'object': 'callback_slot', 'prototype': 18, 'readers': ['slot_caller', 'slot_compare_choices', 'slot_compare_loop', 'slot_is_add'], 'readonly': False, 'targets': ['target_add', 'target_xor'], 'unknown': [], 'writers': ['store_slot']})
- `sc-callback-assembly-20261012/repaired-registry-test.log`: Linker object registrations: exact source slots and guarded cursors retained; unchecked, volatile, mutable, escaped, missing, assembly and changed-stride inputs remain uncertain: pass
- `sc-callback-assembly-20261012/indirect-test.log`: Private scalar/array callbacks retain symbolic writers and known targets; empty compiler barrier and immutable table still close: pass
- `sc-callback-assembly-20261012/indirect-test.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-callback-assembly-20261012/repaired-static-controls/registration-registration_unknown_store-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-callback-assembly-20261012/repaired-static-controls/registration-registration_unknown_store-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-callback-assembly-20261012/repaired.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-callback-assembly-20261012/repaired-static-controls/registration-registration_unknown_store-lowered.bc -disable-output
- `sc-callback-assembly-20261012/repaired-static-controls/registration-registration_unknown_store-selection.log`: #9 0x00007241866cec44 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,380 regular files and read 464 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-callback-assembly-20261012.001.csv](sc-callback-assembly-20261012.001.csv), [sc-callback-assembly-20261012.002.csv](sc-callback-assembly-20261012.002.csv), [sc-callback-assembly-20261012.003.csv](sc-callback-assembly-20261012.003.csv), [sc-callback-assembly-20261012.004.csv](sc-callback-assembly-20261012.004.csv), [sc-callback-assembly-20261012.005.csv](sc-callback-assembly-20261012.005.csv), [sc-callback-assembly-20261012.006.csv](sc-callback-assembly-20261012.006.csv), [sc-callback-assembly-20261012.007.csv](sc-callback-assembly-20261012.007.csv), [sc-callback-assembly-20261012.008.csv](sc-callback-assembly-20261012.008.csv), [sc-callback-assembly-20261012.009.csv](sc-callback-assembly-20261012.009.csv), [sc-callback-assembly-20261012.010.csv](sc-callback-assembly-20261012.010.csv), [sc-callback-assembly-20261012.011.csv](sc-callback-assembly-20261012.011.csv), [sc-callback-assembly-20261012.012.csv](sc-callback-assembly-20261012.012.csv), [sc-callback-assembly-20261012.013.csv](sc-callback-assembly-20261012.013.csv), [sc-callback-assembly-20261012.014.csv](sc-callback-assembly-20261012.014.csv), [sc-callback-assembly-20261012.015.csv](sc-callback-assembly-20261012.015.csv), [sc-callback-assembly-20261012.016.csv](sc-callback-assembly-20261012.016.csv), [sc-callback-assembly-20261012.017.csv](sc-callback-assembly-20261012.017.csv), [sc-callback-assembly-20261012.018.csv](sc-callback-assembly-20261012.018.csv), [sc-callback-assembly-20261012.019.csv](sc-callback-assembly-20261012.019.csv), [sc-callback-assembly-20261012.020.csv](sc-callback-assembly-20261012.020.csv), [sc-callback-assembly-20261012.021.csv](sc-callback-assembly-20261012.021.csv), [sc-callback-assembly-20261012.022.csv](sc-callback-assembly-20261012.022.csv).
