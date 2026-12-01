# rt-runtime-handover-20261012-04.tar.gz

Recorded 2026-10-10 from `results/rt-runtime-handover-20261012-04.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt runtime handover 20261012 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-runtime-handover-20261012-04/rt1-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, splitDebugInlining: false, nameTableKind: None)
- `rt-runtime-handover-20261012-04/rt1-ir.log.gz`: !19 = distinct !DICompileUnit(language: DW_LANG_C11, file: !20, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !21, retainedTypes: !24, splitDebugInlining: false, nameTableKind: None)
- `rt-runtime-handover-20261012-04/rt1-ir.log.gz`: !28 = distinct !DICompileUnit(language: DW_LANG_C11, file: !29, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-runtime-handover-20261012-04/typed-elf-link.log.gz`: libbpf: failed to find BTF info for global/extern symbol 'rt_handover_data'
- `rt-runtime-handover-20261012-04/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-runtime-handover-20261012-04/rt2-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-04/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-04/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-04/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-04/work/rt2-optimized-input.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-04/work/rt2-idioms.bc"], "rc": 0}
- `rt-runtime-handover-20261012-04/rt2-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-04/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-04/work/rt2-types.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-04/work/rt2-assembly-requirements.bc"], "rc": 0}
- `rt-runtime-handover-20261012-04/v2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-04/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-04/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-04/work/v2-idioms.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-04/work/v2-assembly.bc"], "rc": 0}
- `rt-runtime-handover-20261012-04/caller-ir.log.gz`: !2884 = !DILocalVariable(name: "result", scope: !2867, file: !211, line: 44, type: !278)
- `rt-runtime-handover-20261012-04/caller-ir.log.gz`: !3227 = !DIDerivedType(tag: DW_TAG_member, name: "error", scope: !3216, file: !327, line: 17, baseType: !66, size: 32, offset: 896)
- `rt-runtime-handover-20261012-04/caller-ir.log.gz`: !3232 = !DILocalVariable(name: "error", scope: !3200, file: !1406, line: 11, type: !66)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 187 regular files and read 133 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-runtime-handover-20261012-04.tar.gz.001.csv](rt-runtime-handover-20261012-04.tar.gz.001.csv).
