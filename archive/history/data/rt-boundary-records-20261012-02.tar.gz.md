# rt-boundary-records-20261012-02.tar.gz

Recorded 2026-10-10 from `results/rt-boundary-records-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt boundary records 20261012 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-boundary-records-20261012-02/fixture-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, globals: !20, splitDebugInlining: false, nameTableKind: None)
- `rt-boundary-records-20261012-02/fixture-ir.log.gz`: !105 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-boundary-records-20261012-02/provider-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !1033, globals: !7544, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-boundary-records-20261012-02/provider-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-boundary-records-20261012-02/provider-ir.log.gz`: !950 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-boundary-records-20261012-02/fixture-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-boundary-records-20261012-02/work/fixture-types.bc", "-o", "/workspaces/repository/results/rt-boundary-records-20261012-02/work/fixture-assembly-requirements.bc"], "rc": 0}
- `rt-boundary-records-20261012-02/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-boundary-records-20261012-02/fixture-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-02/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-02/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-02/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-02/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-02/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-0
- `rt-boundary-records-20261012-02/provider-ir.log.gz`: !406877 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !406869, file: !406361, line: 20, baseType: !69, size: 32, offset: 320)
- `rt-boundary-records-20261012-02/failure.log.gz`: RuntimeError: publication-link: incompatible prototype or type version: ebpfos_drain_consider
- `rt-boundary-records-20261012-02/prepare-provider.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-boundary-records-20261012-02/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-boundary-records-20261012-02/work/assembly-requirements.bc", "-o", "/workspaces/repository/results/rt-boundary-records-20261012-02/work/provider.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 48 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-boundary-records-20261012-02.tar.gz.001.csv](rt-boundary-records-20261012-02.tar.gz.001.csv).
