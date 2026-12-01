# proto-percpu-hint-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-hint-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/percpu-hint-verified-steps/README.md](../../../experiments/proto/archive/loops/percpu-hint-verified-steps/README.md):

> Analysis, measurements, comparisons,
> native observations, layout, attempts,
> earlier load failures.
> Compressed raw: `results/proto-percpu-hint-verified-steps-20261012-01/`
> through `-04/`. Attempts two and three run separate native guests; the final
> BPF-only repair reuses attempt three's unchanged native code and observations.

Recorded command/input/tool observations:

- `proto-percpu-hint-verified-steps-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-percpu-hint-verified-steps-20261012-01/codegen-0.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -stack-size-section -filetype=obj /workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/0.bc -o /workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/0.o
- `proto-percpu-hint-verified-steps-20261012-01/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-percpu-hint-verified-steps-20261012-01/codegen-0.log.gz`: LLVM ERROR: unimplemented opcode: 191
- `proto-percpu-hint-verified-steps-20261012-01/source-ir.log.gz`: !335 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !336}
- `proto-percpu-hint-verified-steps-20261012-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/shape", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/0.bc"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-01/assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/source.bc", "-o", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/lowered.bc"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/sources/percpu-hint-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/reader.bc"], "rc": 0}
- `proto-percpu-hint-verified-steps-20261012-01/failure.log.gz`: RuntimeError: codegen-0: ts/proto-percpu-hint-verified-steps-20261012-01/work/0.o
- `proto-percpu-hint-verified-steps-20261012-01/failure.log.gz`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/proto-percpu-hint-verified-steps-20261012-01/work/0.bc'.
- `proto-percpu-hint-verified-steps-20261012-01/failure.log.gz`: 2.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@hint_original'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-percpu-hint-verified-steps-20261012-01.tar.gz.001.csv](proto-percpu-hint-verified-steps-20261012-01.tar.gz.001.csv).
