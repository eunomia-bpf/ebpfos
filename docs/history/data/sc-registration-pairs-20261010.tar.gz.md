# sc-registration-pairs-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-registration-pairs-20261010.tar.gz`. Run date 2026-10-10 (name); lane SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc registration pairs 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-registration-pairs-20261010/indirect-controls.log`: 0.	Program arguments: /usr/lib/llvm-18/bin/clang -cc1 -triple x86_64-pc-linux-gnu -emit-obj -dumpdir /workspaces/repository/results/sc-registration-pairs-20261010/indirect-controls/read-residences- -disable-free -clear-ast-before-backend -disable-llvm-verifier -discard-value-names -main-file-name test_read_residences.cpp -mrelocation-model pic -pic-level 2 -pic-is-pie -mframe-pointer=none -fmath-errno -ffp-contract=on -fno-rounding-math -mconstructor-aliases -funwind-tables=2 -target-cpu x86-64 -tune-cpu generic -debugger-tuning=gdb -fdeb
- `sc-registration-pairs-20261010/indirect-controls.log`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-registration-pairs-20261010/static-controls/registration-base-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-registration-pairs-20261010/static-calls.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-registration-pairs-20261010/static-controls/registration-base-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-registration-pairs-20261010/commands.json`: header_after_failure_sha256=b5f6cd4a2c7d046210c137a384a06257012fcdaec05eae468700e1df7eea8c0b
- `sc-registration-pairs-20261010/indirect-controls.log`: /workspaces/repository/tools/componentizer/indirect_calls/../static_calls/pass.cpp:2028:1: error: unknown type name 'lude'
- `sc-registration-pairs-20261010/static-controls-final.log`: Typed lowering, permitted target selection, unpermitted/open refusals: pass
- `sc-registration-pairs-20261010/static-controls-final.log`: Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass
- `sc-registration-pairs-20261010/static-controls-final.log`: Field initializers/stores/arguments retained; distinct fields/objects separated; mutable selection refused: pass
- `sc-registration-pairs-20261010/static-controls-product/registration-registration_unknown_store-selection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-registration-pairs-20261010/static-controls-product/registration-registration_unknown_store-selection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-registration-pairs-20261010/static-calls-product.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-registration-pairs-20261010/static-controls-product/registration-registration_unknown_store-lowered.bc -disable-output
- `sc-registration-pairs-20261010/static-controls-product/registration-registration_unknown_store-selection.log`: #9 0x00007f958c4009ab llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,606 regular files and read 421 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-registration-pairs-20261010.tar.gz.001.csv](sc-registration-pairs-20261010.tar.gz.001.csv), [sc-registration-pairs-20261010.tar.gz.002.csv](sc-registration-pairs-20261010.tar.gz.002.csv), [sc-registration-pairs-20261010.tar.gz.003.csv](sc-registration-pairs-20261010.tar.gz.003.csv), [sc-registration-pairs-20261010.tar.gz.004.csv](sc-registration-pairs-20261010.tar.gz.004.csv), [sc-registration-pairs-20261010.tar.gz.005.csv](sc-registration-pairs-20261010.tar.gz.005.csv), [sc-registration-pairs-20261010.tar.gz.006.csv](sc-registration-pairs-20261010.tar.gz.006.csv), [sc-registration-pairs-20261010.tar.gz.007.csv](sc-registration-pairs-20261010.tar.gz.007.csv), [sc-registration-pairs-20261010.tar.gz.008.csv](sc-registration-pairs-20261010.tar.gz.008.csv), [sc-registration-pairs-20261010.tar.gz.009.csv](sc-registration-pairs-20261010.tar.gz.009.csv), [sc-registration-pairs-20261010.tar.gz.010.csv](sc-registration-pairs-20261010.tar.gz.010.csv), [sc-registration-pairs-20261010.tar.gz.011.csv](sc-registration-pairs-20261010.tar.gz.011.csv), [sc-registration-pairs-20261010.tar.gz.012.csv](sc-registration-pairs-20261010.tar.gz.012.csv), [sc-registration-pairs-20261010.tar.gz.013.csv](sc-registration-pairs-20261010.tar.gz.013.csv), [sc-registration-pairs-20261010.tar.gz.014.csv](sc-registration-pairs-20261010.tar.gz.014.csv), [sc-registration-pairs-20261010.tar.gz.015.csv](sc-registration-pairs-20261010.tar.gz.015.csv), [sc-registration-pairs-20261010.tar.gz.016.csv](sc-registration-pairs-20261010.tar.gz.016.csv), [sc-registration-pairs-20261010.tar.gz.017.csv](sc-registration-pairs-20261010.tar.gz.017.csv), [sc-registration-pairs-20261010.tar.gz.018.csv](sc-registration-pairs-20261010.tar.gz.018.csv), [sc-registration-pairs-20261010.tar.gz.019.csv](sc-registration-pairs-20261010.tar.gz.019.csv), [sc-registration-pairs-20261010.tar.gz.020.csv](sc-registration-pairs-20261010.tar.gz.020.csv), [sc-registration-pairs-20261010.tar.gz.021.csv](sc-registration-pairs-20261010.tar.gz.021.csv).
