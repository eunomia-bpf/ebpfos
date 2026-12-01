# p-native-irq-differential-20261012

Recorded 2026-10-10 from `results/p-native-irq-differential-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/p-asm-files/native-irq-differential-20261012.md](../../../experiments/p-asm-files/native-irq-differential-20261012.md).

Recorded command/input/tool observations:

- `p-native-irq-differential-20261012/candidate-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `p-native-irq-differential-20261012/candidate-readback.log.gz`: !28 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `p-native-irq-differential-20261012/oracle-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !9388, globals: !9390, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-irq-differential-20261012/comparison.json.gz`: contract_mismatches=0
- `p-native-irq-differential-20261012/comparison.json.gz`: full_snapshot_mismatches=0
- `p-native-irq-differential-20261012/candidate-readback.log.gz`: !14 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !12, file: !7, line: 24, baseType: !15, size: 32)
- `p-native-irq-differential-20261012/candidate/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-irq-differential-20261012/candidate/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-irq-differential-20261012/candidate/verifier.log.gz`: processed 20 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 89 regular files and read 66 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-irq-differential-20261012.001.csv](p-native-irq-differential-20261012.001.csv).
