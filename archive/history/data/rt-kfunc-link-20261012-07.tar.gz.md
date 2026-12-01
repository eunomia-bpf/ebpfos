# rt-kfunc-link-20261012-07.tar.gz

Recorded 2026-10-10 from `results/rt-kfunc-link-20261012-07.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/kfunc-analysis.md](../../archive/experiments/rt-component-runtime/kfunc-analysis.md):

> Final raw evidence is `results/rt-kfunc-link-20261012-07/`: compressed sources,
> IR, objects, disassembly, compiler records, both serial streams, guest output
> archives, verifier logs and `work.tar.gz`. Four-vCPU/1-GiB guests use KVM and the
> same in-place L1 image `.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`,
> SHA256 `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
> Linux is 7.1.8; compilation uses LLVM 18.1.3. The base compiler inventory is
> retained in `context.json.gz`; the actual ABI override and its built bytes are
> recorded in `compiler-record.json.gz`. That pass is rebuilt from committed
> `f24fac1f7` with its complete relative include tree. The runner now also reports
> this override directly in future context records. No verifier code or budget
> changes. The final program has six checked functions; verification processes
> 325 instructions with the unchanged one-million-instruction limit.

Recorded command/input/tool observations:

- `rt-kfunc-link-20261012-07/short-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !40, splitDebugInlining: false, nameTableKind: None)
- `rt-kfunc-link-20261012-07/short-ir.log.gz`: !56 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-kfunc-link-20261012-07/ordinary-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !39, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-kfunc-link-20261012-07/compiled/matching.log.gz`: RESULT calls=16384 failures=0
- `rt-kfunc-link-20261012-07/compiled/short.log.gz`: libbpf: prog 'rt_kfunc_entry': BPF program load failed: -EINVAL
- `rt-kfunc-link-20261012-07/provider-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-kfunc-link-20261012-07/work/source.bc", "-o", "/workspaces/repository/results/rt-kfunc-link-20261012-07/work/provider-idioms.bc"], "rc": 0}
- `rt-kfunc-link-20261012-07/short-ir.log.gz`: !294 = !DILocalVariable(name: "result", scope: !286, file: !32, line: 38, type: !8)
- `rt-kfunc-link-20261012-07/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-kfunc-link-20261012-07/scalar-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-kfunc-link-20261012-07/work/scalar-idioms.bc", "-o", "/workspaces/repository/results/rt-kfunc-link-20261012-07/work/scalar-assembly.bc"], "rc": 0}
- `rt-kfunc-link-20261012-07/provider-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-kfunc-link-20261012-07/work/provider-optimize.bc", "-o", "/workspaces/repository/results/rt-kfunc-link-20261012-07/work/provider-memory-lowering.bc"], "rc": 0}
- `rt-kfunc-link-20261012-07/missing-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-07/work/compiler/roundtr

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 147 regular files and read 107 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-kfunc-link-20261012-07.tar.gz.001.csv](rt-kfunc-link-20261012-07.tar.gz.001.csv).
