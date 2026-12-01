# rt-segcblist-group-20261014-01

Recorded 2026-10-10 from `results/rt-segcblist-group-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt segcblist group 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-segcblist-group-20261014-01/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !865, globals: !2181, splitDebugInlining: false, nameTableKind: None)
- `rt-segcblist-group-20261014-01/manager-ir.log.gz`: !2185 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2186, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2187, retainedTypes: !2188, globals: !3309, splitDebugInlining: false, nameTableKind: None)
- `rt-segcblist-group-20261014-01/manager-ir.log.gz`: !3321 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3322, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3323, retainedTypes: !3329, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-segcblist-group-20261014-01/entry1-source.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/segcblist_component.c:50:23: error: member reference base type 'long' is not a structure or union
- `rt-segcblist-group-20261014-01/entry1-source.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/segcblist_component.c:75:11: error: member reference base type 'long' is not a structure or union
- `rt-segcblist-group-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-202
- `rt-segcblist-group-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-segcblist-group-20261014-01/manager-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-0
- `rt-segcblist-group-20261014-01/v1-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-segcblist-group-20261014-01/work
- `rt-segcblist-group-20261014-01/failure.log.gz`: RuntimeError: entry1-source: /workspaces/repository/archive/experiments/rt-component-runtime/segcblist_component.c:50:23: error: member reference base type 'long' is not a structure or union
- `rt-segcblist-group-20261014-01/failure.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/segcblist_component.c:75:11: error: member reference base type 'long' is not a structure or union

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 192 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-segcblist-group-20261014-01.001.csv](rt-segcblist-group-20261014-01.001.csv).
