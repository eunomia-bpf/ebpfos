# p-native-source-20261012.tar.gz

Recorded 2026-10-10 from `results/p-native-source-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/p-asm-files/native-source-20261012.md](../../../experiments/p-asm-files/native-source-20261012.md).

Recorded command/input/tool observations:

- `p-native-source-20261012/spin-late-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !11, globals: !32, splitDebugInlining: false, nameTableKind: None)
- `p-native-source-20261012/spin-late-readback.log.gz`: !101 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-source-20261012/spin-lto-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !11, globals: !32, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-source-20261012/initial-caller-count.json.gz`: reason=One of 35 retained caller definitions already had its only native call; 34 gain sites
- `p-native-source-20261012/checks.json.gz`: [0].pass_=true
- `p-native-source-20261012/checks.json.gz`: [1].pass_=true
- `p-native-source-20261012/checks.json.gz`: [70].pass_=true
- `p-native-source-20261012/checks.json.gz`: [71].pass_=true
- `p-native-source-20261012/checks.json.gz`: [72].pass_=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 56 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-source-20261012.tar.gz.001.csv](p-native-source-20261012.tar.gz.001.csv).
