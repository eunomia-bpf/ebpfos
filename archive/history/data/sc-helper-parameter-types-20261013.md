# sc-helper-parameter-types-20261013

Recorded 2026-10-10 from `results/sc-helper-parameter-types-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc helper parameter types 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-helper-parameter-types-20261013/before-wk.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=.build/sc-helper-parameter-types-20261013/before-bindings.so -passes=ebpfos-indirect-lower,verify .build/sc-helper-parameter-types-20261013/wk-callers.bc -o .build/sc-helper-parameter-types-20261013/before-wk.bc

Observed results (source statements, including failed attempts):

- `sc-helper-parameter-types-20261013/baseline-controls.log.gz`: before-controls: .build/sc-helper-parameter-types-20261013/before/tools/componentizer/indirect_calls/test_callback_values.cpp:317: void checkLiteralRecordControls(const char *, const char *): Assertion `dependency==!expected && direct==expected && !indirect' failed.
- `sc-helper-parameter-types-20261013/controls-build.log.gz`: .build/sc-helper-parameter-types-20261013/after/tools/componentizer/indirect_calls/test_callback_values.cpp:301:32: error: incompatible operand types ('Argument *' and 'Constant *')
- `sc-helper-parameter-types-20261013/controls.log.gz`: {"kind":"lowered_memory_control","mode":"data-write","pass":true,"scoped_callback_write":false,"unknown_writes":false}
- `sc-helper-parameter-types-20261013/controls.log.gz`: {"kind":"lowered_memory_control","mode":"data-read","pass":true,"scoped_callback_write":false,"unknown_writes":false}
- `sc-helper-parameter-types-20261013/before-wk.log.gz`: #9 0x00007e0395e00d83 (anonymous namespace)::IndirectLower::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-helper-parameter-types-20261013/before-wk.log.gz`: #10 0x00007e0395dec58d llvm::detail::PassModel<llvm::Module, (anonymous namespace)::IndirectLower, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-helper-parameter-types-20261013/before-units.log.gz`: units: /usr/lib/llvm-18/include/llvm/Support/Casting.h:109: static bool llvm::isa_impl_cl<llvm::ValueAsMetadata, const llvm::Metadata *>::doit(const From *) [To = llvm::ValueAsMetadata, From = const llvm::Metadata *]: Assertion `Val && "isa<> used on a null pointer"' failed.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 540 regular files and read 109 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-helper-parameter-types-20261013.001.csv](sc-helper-parameter-types-20261013.001.csv).
