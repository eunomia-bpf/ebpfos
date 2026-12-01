# rt-runtime-handover-20261012-05.tar.gz

Recorded 2026-10-10 from `results/rt-runtime-handover-20261012-05.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt runtime handover 20261012 05. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-runtime-handover-20261012-05/stale-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !42, splitDebugInlining: false, nameTableKind: None)
- `rt-runtime-handover-20261012-05/stale-ir.log.gz`: !224 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-runtime-handover-20261012-05/rt1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !42, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-runtime-handover-20261012-05/v2-ir.log.gz`: !949 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-runtime-handover-20261012-05/v2-ir.log.gz`: !950 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-runtime-handover-20261012-05/rt2-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-05/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-05/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-05/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-05/work/rt2-optimized-input.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-05/work/rt2-idioms.bc"], "rc": 0}
- `rt-runtime-handover-20261012-05/global-matching-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/rt-handover-prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-05/global-controls/matching.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-05/global-controls/matching-prepared.bc"], "rc": 0}
- `rt-runtime-handover-20261012-05/stale-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-05/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-05/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-runtime-handover-20261012-05/work/compiler/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-runtime-handover-20261012-05/work/stale-source.bc", "-o", "/workspaces/repository/results/rt-runtime-handover-20261012-05/work/stale-idioms.bc"], "rc": 0}
- `rt-runtime-handover-20261012-05/caller-ir.log.gz`: !3375 = !DILocalVariable(name: "error", scope: !3369, file: !1209, line: 101, type: !61)
- `rt-runtime-handover-20261012-05/caller-ir.log.gz`: !3561 = !DILocalVariable(name: "result", scope: !3551, file: !355, line: 44, type: !414)
- `rt-runtime-handover-20261012-05/caller-ir.log.gz`: !3896 = !DILocalVariable(name: "error", scope: !3877, file: !2205, line: 11, type: !61)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 263 regular files and read 192 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-runtime-handover-20261012-05/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-05/native/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-05/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-runtime-handover-20261012-05/native/storage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [rt-runtime-handover-20261012-05.tar.gz.001.csv](rt-runtime-handover-20261012-05.tar.gz.001.csv), [rt-runtime-handover-20261012-05.tar.gz.002.csv](rt-runtime-handover-20261012-05.tar.gz.002.csv).
