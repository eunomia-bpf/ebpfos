# sc-key-assembly-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-key-assembly-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/KEY-ASSEMBLY-EFFECTS-20261012.md](../../archive/experiments/sc-static-calls/KEY-ASSEMBLY-EFFECTS-20261012.md):

> Paired checks on eleven canonical APIC source functions produce identical
> read/write rows: both bindings remain open. This repairs source-effect safety;
> it closes neither the unknown update destinations nor the image's write ledger.
> LLVM/Clang 18.1.3; canonical IR/BTF read in place. No image batch or guest run.
>
> Key CSV. Frozen sources, malformed first
> input, premature test launch, reproduced omission and successful checks:
> `results/sc-key-assembly-20261012.tar.gz`.

Recorded command/input/tool observations:

- `sc-key-assembly-20261012/before-controls/__SCK__nonnull_void-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/before.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-assembly-20261012/before-controls/null-lowered.bc -disable-output
- `sc-key-assembly-20261012/before-controls/__SCK__null_open-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/before.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-assembly-20261012/before-controls/null-lowered.bc -disable-output
- `sc-key-assembly-20261012/before-controls/__SCK__null_read-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/before.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-assembly-20261012/before-controls/null-lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-key-assembly-20261012/before-controls/__SCK__nonnull_void-null-rejection.log`: LLVM ERROR: binding selection is not a defined permitted target
- `sc-key-assembly-20261012/before-controls/__SCK__null_open-null-rejection.log`: LLVM ERROR: cannot publish an unresolved static-call target set
- `sc-key-assembly-20261012/before-controls/__SCK__nonnull_void-null-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/sc-key-assembly-20261012/before.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/results/sc-key-assembly-20261012/before-controls/null-lowered.bc -disable-output
- `sc-key-assembly-20261012/before-controls/__SCK__nonnull_void-null-rejection.log`: #9 0x0000743faa263a8e llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-key-assembly-20261012/wk-status-readback.md`: | loop_bound: infinite loop detected at insn # | 199 | U |
- `sc-key-assembly-20261012/wk-status-readback.md`: | pointer_provenance: # invalid mem access 'scalar' | 128 | V |
- `sc-key-assembly-20261012/wk-status-readback.md`: U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T210138Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,404 regular files and read 484 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-key-assembly-20261012/before-apic.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-key-assembly-20261012/candidate-apic.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-key-assembly-20261012.tar.gz.001.csv](sc-key-assembly-20261012.tar.gz.001.csv), [sc-key-assembly-20261012.tar.gz.002.csv](sc-key-assembly-20261012.tar.gz.002.csv), [sc-key-assembly-20261012.tar.gz.003.csv](sc-key-assembly-20261012.tar.gz.003.csv), [sc-key-assembly-20261012.tar.gz.004.csv](sc-key-assembly-20261012.tar.gz.004.csv), [sc-key-assembly-20261012.tar.gz.005.csv](sc-key-assembly-20261012.tar.gz.005.csv), [sc-key-assembly-20261012.tar.gz.006.csv](sc-key-assembly-20261012.tar.gz.006.csv), [sc-key-assembly-20261012.tar.gz.007.csv](sc-key-assembly-20261012.tar.gz.007.csv), [sc-key-assembly-20261012.tar.gz.008.csv](sc-key-assembly-20261012.tar.gz.008.csv), [sc-key-assembly-20261012.tar.gz.009.csv](sc-key-assembly-20261012.tar.gz.009.csv), [sc-key-assembly-20261012.tar.gz.010.csv](sc-key-assembly-20261012.tar.gz.010.csv), [sc-key-assembly-20261012.tar.gz.011.csv](sc-key-assembly-20261012.tar.gz.011.csv), [sc-key-assembly-20261012.tar.gz.012.csv](sc-key-assembly-20261012.tar.gz.012.csv), [sc-key-assembly-20261012.tar.gz.013.csv](sc-key-assembly-20261012.tar.gz.013.csv), [sc-key-assembly-20261012.tar.gz.014.csv](sc-key-assembly-20261012.tar.gz.014.csv), [sc-key-assembly-20261012.tar.gz.015.csv](sc-key-assembly-20261012.tar.gz.015.csv), [sc-key-assembly-20261012.tar.gz.016.csv](sc-key-assembly-20261012.tar.gz.016.csv), [sc-key-assembly-20261012.tar.gz.017.csv](sc-key-assembly-20261012.tar.gz.017.csv), [sc-key-assembly-20261012.tar.gz.018.csv](sc-key-assembly-20261012.tar.gz.018.csv).
