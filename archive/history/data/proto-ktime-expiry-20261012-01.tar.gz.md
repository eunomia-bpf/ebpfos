# proto-ktime-expiry-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-ktime-expiry-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/compiler-wrapper-induced-pointer-analysis-opacity.md](../../../docs/lessons/compiler-wrapper-induced-pointer-analysis-opacity.md):

> The October 12 expiry conversion prototype
> retains the same observation-order trap in
> `results/proto-ktime-expiry-20261012-01/`: source-clock observation runs after
> wrapping and includes the wrapper's argument loads, then aborts with
> `Unknown source global read`. No BPF object or guest is produced. The `-02`
> retry observes the original body before creating argument loads. Both source
> retry edges then compile and independently verify; 840 original stable calls
> and 840 scheduled compiled comparisons pass with unchanged limits. The
> wrapper loads are kept as wrapper operations rather than treated as clock
> reads or suppressed. Scheduled readers still establish no live memory or
> concurrent-writer authority.

Recorded command/input/tool observations:

- `proto-ktime-expiry-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-ktime-expiry-20261012-01/source-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !402, globals: !4186, splitDebugInlining: false, nameTableKind: None)
- `proto-ktime-expiry-20261012-01/source-ir.log.gz`: !4248 = distinct !DICompileUnit(language: DW_LANG_C11, file: !4249, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4250, retainedTypes: !4251, globals: !7559, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-ktime-expiry-20261012-01/shape-0.log.gz`: LLVM ERROR: Unknown source global read
- `proto-ktime-expiry-20261012-01/source-ir.log.gz`: !3453 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3446, file: !354, line: 100, baseType: !3454, size: 64, offset: 128)
- `proto-ktime-expiry-20261012-01/assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-ktime-expiry-20261012-01/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-ktime-expiry-20261012-01/work/source.bc", "-o", "/workspaces/repository/results/proto-ktime-expiry-20261012-01/work/lowered.bc"], "rc": 0}
- `proto-ktime-expiry-20261012-01/reader-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-fshort-wchar", "-O2", "-g", "-emit-llvm", "-c", "/workspaces/repository/results/proto-ktime-expiry-20261012-01/work/sources/ktime-expiry-verified-steps/reader.bpf.c", "-o", "/workspaces/repository/results/proto-ktime-expiry-20261012-01/work/reader.bc"], "rc": 0}
- `proto-ktime-expiry-20261012-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/ktime-expiry-verified-steps/run.py", line 32, in main
- `proto-ktime-expiry-20261012-01/failure.log.gz`: File "/workspaces/repository/experiments/proto/archive/loops/ktime-expiry-verified-steps/run.py", line 10, in command
- `proto-ktime-expiry-20261012-01/failure.log.gz`: RuntimeError: shape-0: LLVM ERROR: Unknown source global read

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 21 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-ktime-expiry-20261012-01.tar.gz.001.csv](proto-ktime-expiry-20261012-01.tar.gz.001.csv).
