# proto-refcount-outlined-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-refcount-outlined-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/refcount-outlined-tail/analysis.md](../../../experiments/proto/archive/loops/refcount-outlined-tail/analysis.md):

> `results/proto-refcount-outlined-20261014-01/` freezes the first build. Inline
> variants codegen, but outlining stops because LLVM `getExitBlocks` repeats the
> same exit for different loop predecessors. The existing one-entry check needs
> `getUniqueExitBlocks`. There is no native build or KVM execution in this
> attempt. The correction changes selection of the suffix, not source control
> flow or checker behavior.

Recorded command/input/tool observations:

- `proto-refcount-outlined-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-refcount-outlined-20261014-01/ir-1.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-refcount-outlined-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-refcount-outlined-20261014-01/shape-2.log.gz`: LLVM ERROR: Expected one common source exit
- `proto-refcount-outlined-20261014-01/failure.log.gz`: RuntimeError: shape-2: LLVM ERROR: Expected one common source exit
- `proto-refcount-outlined-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-refcount-outlined-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-refcount-outlined-20261014-01/ir-1.log.gz`: !49 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-refcount-outlined-20261014-01/shape-build.log.gz`: /workspaces/repository/results/proto-refcount-outlined-20261014-01/work/sources/refcount-outlined-tail/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-refcount-outlined-20261014-01/existing-machine-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", "/workspaces/repository/results/proto-refcount-outlined-20261014-01/work/assembly.so", "-passes=p-x86-lower", "/workspaces/repository/results/proto-refcount-outlined-20261014-01/work/scope.bc", "-o", "/workspaces/repository/results/proto-refcount-outlined-20261014-01/work/machine.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 36 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-refcount-outlined-20261014-01.tar.gz.001.csv](proto-refcount-outlined-20261014-01.tar.gz.001.csv).
