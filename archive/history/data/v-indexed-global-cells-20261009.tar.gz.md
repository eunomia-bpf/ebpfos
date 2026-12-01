# v-indexed-global-cells-20261009.tar.gz

Recorded 2026-10-10 from `results/v-indexed-global-cells-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 6,787,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Indexed-global-cell raw: `results/v-indexed-global-cells-20261009.tar.gz`
> (whole-image LLVM comparison, core compiler outputs and prior WK row, focused
> exclusions, separate KVM boots, baseline rejection and initial diagnostics,
> exact sources/binaries). Type source base `5c1c7a93` plus this rule; other
> stages frozen from WK `181325`, execution image #108. Kernel admission and
> new-rule admission awaits WK; canonical IR/BTF/images referenced only.

Recorded command/input/tool observations:

- `v-indexed-global-cells-20261009/focused-matched/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !15, splitDebugInlining: false, nameTableKind: None)
- `v-indexed-global-cells-20261009/focused-matched/twice-ir.log`: !73 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-indexed-global-cells-20261009/focused-matched/baseline-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !15, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-indexed-global-cells-20261009/baseline-differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-indexed-global-cells-20261009/baseline-differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-indexed-global-cells-20261009/focused-matched/twice-ir.log`: !253 = distinct !DISubprogram(name: "unbounded", scope: !3, file: !3, line: 33, type: !148, scopeLine: 33, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !254)
- `v-indexed-global-cells-20261009/focused-matched/baseline-ir.log`: !253 = distinct !DISubprogram(name: "unbounded", scope: !3, file: !3, line: 33, type: !148, scopeLine: 33, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !254)
- `v-indexed-global-cells-20261009/focused-matched/source-ir.log`: !251 = distinct !DISubprogram(name: "unbounded", scope: !3, file: !3, line: 33, type: !146, scopeLine: 33, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !252)
- `v-indexed-global-cells-20261009.tar.gz:artifact-counts`: member_bytes=15993578
- `v-indexed-global-cells-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `v-indexed-global-cells-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=6

The extract contains 1,300 observation/field/table rows from 18 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 160 regular files and read 81 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-indexed-global-cells-20261009.tar.gz.001.csv](v-indexed-global-cells-20261009.tar.gz.001.csv).
