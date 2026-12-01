# rt-boundary-records-20261012-03.tar.gz

Recorded 2026-10-10 from `results/rt-boundary-records-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt boundary records 20261012 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-boundary-records-20261012-03/boundary-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, globals: !20, splitDebugInlining: false, nameTableKind: None)
- `rt-boundary-records-20261012-03/boundary-ir.log.gz`: !96 = distinct !DICompileUnit(language: DW_LANG_C11, file: !97, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !98, retainedTypes: !1125, globals: !7630, splitDebugInlining: false, nameTableKind: None)
- `rt-boundary-records-20261012-03/boundary-ir.log.gz`: !7633 = distinct !DICompileUnit(language: DW_LANG_C11, file: !7634, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !7635, retainedTypes: !8080, globals: !15619, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-boundary-records-20261012-03/boundary-ir.log.gz`: !1041 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-boundary-records-20261012-03/boundary-ir.log.gz`: !1042 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-boundary-records-20261012-03/boundary-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-03/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-03/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-boundary-records-20261012-03/work/boundary-idioms.bc", "-o", "/workspaces/repository/results/rt-boundary-records-20261012-03/work/boundary-assembly.bc"], "rc": 0}
- `rt-boundary-records-20261012-03/fixture-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-boundary-records-20261012-03/work/fixture-types.bc", "-o", "/workspaces/repository/results/rt-boundary-records-20261012-03/work/fixture-assembly-requirements.bc"], "rc": 0}
- `rt-boundary-records-20261012-03/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-boundary-records-20261012-03/failure.log.gz`: RuntimeError: control: /workspaces/repository/archive/experiments/rt-component-runtime/boundary_control.cpp:67:2: error: must use 'struct' tag to refer to type 'rt_boundary_data' in this scope
- `rt-boundary-records-20261012-03/failure.log.gz`: 1 error generated.
- `rt-boundary-records-20261012-03/prepare-provider.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-03/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-boundary-records-20261012-03/work/assembly-requirements.bc", "-o", "/workspaces/repository/results/rt-boundary-records-20261012-03/work/provider.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 70 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-boundary-records-20261012-03.tar.gz.001.csv](rt-boundary-records-20261012-03.tar.gz.001.csv).
