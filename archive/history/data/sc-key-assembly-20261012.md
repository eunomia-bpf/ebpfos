# sc-key-assembly-20261012

Recorded 2026-10-10 from `results/sc-key-assembly-20261012`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc key assembly 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-key-assembly-20261012/before-controls/__SCK__null_read-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/before.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-assembly-20261012/before-controls/null-lowered.bc -disable-output
- `sc-key-assembly-20261012/before-controls/__SCK__nonnull_void-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/before.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-assembly-20261012/before-controls/null-lowered.bc -disable-output
- `sc-key-assembly-20261012/before-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/before.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-assembly-20261012/before-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-key-assembly-20261012/premature-candidate-test.log`: LLVM ERROR: Could not load library '/workspaces/repository/results/sc-key-assembly-20261012/candidate.so': /workspaces/repository/results/sc-key-assembly-20261012/candidate.so: cannot open shared object file: No such file or directory
- `sc-key-assembly-20261012/premature-candidate-test.log`: subprocess.CalledProcessError: Command '['opt', '-load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/candidate.so', '-passes=ebpfos-static-call-lower,verify', '/workspaces/repository/results/sc-key-assembly-20261012/candidate-controls/null.bc', '-o', '/workspaces/repository/results/sc-key-assembly-20261012/candidate-controls/null-lowered.bc']' returned non-zero exit status 1.
- `sc-key-assembly-20261012/premature-candidate-test.log`: run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
- `sc-key-assembly-20261012/before-corrected-controls/__SCK__null_open-null-rejection.log`: #9 0x000072e2944a1bf4 llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-key-assembly-20261012/before-corrected-controls/effects.json`: update_site_count=3
- `sc-key-assembly-20261012/before-corrected-controls/key_store_control.json`: update_site_count=4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,395 regular files and read 479 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-key-assembly-20261012/before-apic.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-key-assembly-20261012/candidate-apic.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-key-assembly-20261012.001.csv](sc-key-assembly-20261012.001.csv), [sc-key-assembly-20261012.002.csv](sc-key-assembly-20261012.002.csv), [sc-key-assembly-20261012.003.csv](sc-key-assembly-20261012.003.csv), [sc-key-assembly-20261012.004.csv](sc-key-assembly-20261012.004.csv), [sc-key-assembly-20261012.005.csv](sc-key-assembly-20261012.005.csv), [sc-key-assembly-20261012.006.csv](sc-key-assembly-20261012.006.csv), [sc-key-assembly-20261012.007.csv](sc-key-assembly-20261012.007.csv), [sc-key-assembly-20261012.008.csv](sc-key-assembly-20261012.008.csv), [sc-key-assembly-20261012.009.csv](sc-key-assembly-20261012.009.csv), [sc-key-assembly-20261012.010.csv](sc-key-assembly-20261012.010.csv), [sc-key-assembly-20261012.011.csv](sc-key-assembly-20261012.011.csv), [sc-key-assembly-20261012.012.csv](sc-key-assembly-20261012.012.csv), [sc-key-assembly-20261012.013.csv](sc-key-assembly-20261012.013.csv), [sc-key-assembly-20261012.014.csv](sc-key-assembly-20261012.014.csv), [sc-key-assembly-20261012.015.csv](sc-key-assembly-20261012.015.csv), [sc-key-assembly-20261012.016.csv](sc-key-assembly-20261012.016.csv), [sc-key-assembly-20261012.017.csv](sc-key-assembly-20261012.017.csv), [sc-key-assembly-20261012.018.csv](sc-key-assembly-20261012.018.csv).
