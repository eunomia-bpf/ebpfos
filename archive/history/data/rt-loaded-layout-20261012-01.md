# rt-loaded-layout-20261012-01

Recorded 2026-10-10 from `results/rt-loaded-layout-20261012-01`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt loaded layout 20261012 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-loaded-layout-20261012-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !867, globals: !2226, splitDebugInlining: false, nameTableKind: None)
- `rt-loaded-layout-20261012-01/entry2-ir.log.gz`: !2250 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-loaded-layout-20261012-01/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !867, globals: !2226, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-loaded-layout-20261012-01/program_migration-source.log.gz`: /workspaces/repository/runtime/link/compiled/program_migration.c:6:65: error: use of undeclared identifier 'EINVAL'
- `rt-loaded-layout-20261012-01/program_migration-source.log.gz`: /workspaces/repository/runtime/link/compiled/program_migration.c:7:103: error: use of undeclared identifier 'EINVAL'
- `rt-loaded-layout-20261012-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-loaded-layout-20261012-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-loaded-layout-20261012-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-loaded-layout-20261012-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/wor
- `rt-loaded-layout-20261012-01/entry2-ir.log.gz`: !637 = !DIEnumerator(name: "TCX_PASS", value: 0)
- `rt-loaded-layout-20261012-01/failure.log.gz`: /workspaces/repository/runtime/link/compiled/program_migration.c:32:55: error: use of undeclared identifier 'EINVAL'
- `rt-loaded-layout-20261012-01/failure.log.gz`: /workspaces/repository/runtime/link/compiled/program_migration.c:41:55: error: use of undeclared identifier 'EINVAL'
- `rt-loaded-layout-20261012-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-layout-20261012-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-loaded-layout-20261012-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-loaded-layout-20261012-01/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 182 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-loaded-layout-20261012-01.001.csv](rt-loaded-layout-20261012-01.001.csv).
