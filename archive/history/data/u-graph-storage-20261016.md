# u-graph-storage-20261016

Recorded 2026-10-10 from `results/u-graph-storage-20261016`. Run date 2026-10-16 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u graph storage 20261016. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `u-graph-storage-20261016/replay/2943/recorded-plugin-after.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/u-graph-storage-20261016/plugins/kernel-globals.so -passes=ebpfos-native-kernel-globals,verify .build/u-graph-storage-20261016/replay/2943/assembly.bc -o .build/u-graph-storage-20261016/replay/2943/after-recorded.bc
- `u-graph-storage-20261016/replay/2943/recorded-plugin-before.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/u-graph-storage-20261016/plugins/kernel-globals.so -passes=ebpfos-native-kernel-globals,verify .build/u-graph-storage-20261016/replay/2943/assembly.bc -o .build/u-graph-storage-20261016/replay/2943/before-recorded.bc
- `u-graph-storage-20261016/replay/2943/text.log.gz`: !15 = distinct !DICompileUnit(language: DW_LANG_C11, file: !16, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-graph-storage-20261016/probe-after.log.gz`: mismatch offset=2f4c0 dwarf=19:mem_cgroup native=7:mem_cgroup id=59298
- `u-graph-storage-20261016/replay/2943/recorded-plugin-after.log.gz`: LLVM ERROR: live Linux allocation lacks real kernel storage
- `u-graph-storage-20261016/identity.json`: admitted_baseline=/workspaces/repository/results/wk-busybox-open-scope-20261016T025403Z
- `u-graph-storage-20261016/identity.json`: compiler.loop-counts.so=8595a398276cc8189c875e28e3f52443542d4a7f439c17a6f8547694eccef2f8
- `u-graph-storage-20261016/native-prefix.json`: checks[0].original_type_count=73165
- `u-graph-storage-20261016/cut/text.log.gz`: !2899021 = !DILocalVariable(name: "result", scope: !2899015, file: !92237, line: 113, type: !69)
- `u-graph-storage-20261016/cut/text.log.gz`: !2900689 = !DILabel(scope: !2900614, name: "error", file: !85266, line: 2769)
- `u-graph-storage-20261016/cut/text.log.gz`: !2901526 = !DILabel(scope: !2901508, name: "fail", file: !85266, line: 1129)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,049 regular files and read 1,312 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-graph-storage-20261016/source-cut.log.gz: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [u-graph-storage-20261016.001.csv](u-graph-storage-20261016.001.csv), [u-graph-storage-20261016.002.csv](u-graph-storage-20261016.002.csv), [u-graph-storage-20261016.003.csv](u-graph-storage-20261016.003.csv), [u-graph-storage-20261016.004.csv](u-graph-storage-20261016.004.csv), [u-graph-storage-20261016.005.csv](u-graph-storage-20261016.005.csv).
