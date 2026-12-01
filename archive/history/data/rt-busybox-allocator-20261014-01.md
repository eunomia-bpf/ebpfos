# rt-busybox-allocator-20261014-01

Recorded 2026-10-10 from `results/rt-busybox-allocator-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt busybox allocator 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-busybox-allocator-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !344, globals: !828, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-allocator-20261014-01/component2-ir.log.gz`: !873 = distinct !DICompileUnit(language: DW_LANG_C11, file: !874, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !875, retainedTypes: !940, globals: !1007, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-allocator-20261014-01/component2-ir.log.gz`: !1014 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1015, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1016, retainedTypes: !1569, globals: !6009, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-busybox-allocator-20261014-01/component2-ir.log.gz`: !1516 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-busybox-allocator-20261014-01/component2-ir.log.gz`: !1517 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-busybox-allocator-20261014-01/secondary2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-2026
- `rt-busybox-allocator-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-allocator-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-allocator-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-busybox-allocator-20261014-01/work/allocator/writes.tsv`: numeric.count.min=1.0
- `rt-busybox-allocator-20261014-01/work/allocator/writes.tsv`: numeric.count.max=1.0
- `rt-busybox-allocator-20261014-01/work/allocator/writes.tsv`: numeric.count.sum=13.0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 277 regular files and read 111 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-allocator-20261014-01.001.csv](rt-busybox-allocator-20261014-01.001.csv).
