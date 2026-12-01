# rt-kfunc-link-20261012-03.tar.gz

Recorded 2026-10-10 from `results/rt-kfunc-link-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt kfunc link 20261012 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-kfunc-link-20261012-03/short-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !40, splitDebugInlining: false, nameTableKind: None)
- `rt-kfunc-link-20261012-03/short-ir.log.gz`: !56 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-kfunc-link-20261012-03/ordinary-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !39, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-kfunc-link-20261012-03/provider-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-kfunc-link-20261012-03/provider-ir.log.gz`: !950 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-kfunc-link-20261012-03/global-matching-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/global-controls/matching.bc", "-o", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/global-controls/matching-prepared.bc"], "rc": 0}
- `rt-kfunc-link-20261012-03/provider-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/source.bc", "-o", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/provider-idioms.bc"], "rc": 0}
- `rt-kfunc-link-20261012-03/short-ir.log.gz`: !294 = !DILocalVariable(name: "result", scope: !286, file: !32, line: 38, type: !8)
- `rt-kfunc-link-20261012-03/scalar-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/scalar-idioms.bc", "-o", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/scalar-assembly.bc"], "rc": 0}
- `rt-kfunc-link-20261012-03/provider-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/provider-optimize.bc", "-o", "/workspaces/repository/results/rt-kfunc-link-20261012-03/work/provider-memory-lowering.bc"], "rc": 0}
- `rt-kfunc-link-20261012-03/missing-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-kfunc-link-20261012-03/work/compiler/roundtr

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 150 regular files and read 111 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-kfunc-link-20261012-03.tar.gz.001.csv](rt-kfunc-link-20261012-03.tar.gz.001.csv).
