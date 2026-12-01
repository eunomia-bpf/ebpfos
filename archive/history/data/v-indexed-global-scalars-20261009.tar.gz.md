# v-indexed-global-scalars-20261009.tar.gz

Recorded 2026-10-10 from `results/v-indexed-global-scalars-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 10,612,736 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Indexed-scalar raw: `results/v-indexed-global-scalars-20261009.tar.gz` (core
> compiler comparison, four regression compilations, focused checks, separate
> KVM logs, independent baseline rejection and initial driver diagnostic,
> tested sources/binaries). LLVM 18.1.3; native image #10, eBPF image #108;
> canonical assets referenced only. Admission awaits WK; completed build removed.

Recorded command/input/tool observations:

- `v-core-types-20261009/host-final/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !14, splitDebugInlining: false, nameTableKind: None)
- `v-core-types-20261009/host-final/twice-ir.log`: !65 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-core-types-20261009/host-final/baseline-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !14, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-core-types-20261009/kvm-baseline-body/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-core-types-20261009/kvm-baseline-body/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-core-types-20261009/host-final/twice-ir.log`: !66 = distinct !DISubprogram(name: "unbounded", scope: !3, file: !3, line: 13, type: !67, scopeLine: 13, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !69)
- `v-core-types-20261009/host-final/baseline-ir.log`: !64 = distinct !DISubprogram(name: "unbounded", scope: !3, file: !3, line: 13, type: !65, scopeLine: 13, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !67)
- `v-core-types-20261009/host-final/missing-ir.log`: !66 = distinct !DISubprogram(name: "unbounded", scope: !3, file: !3, line: 13, type: !67, scopeLine: 13, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !69)
- `v-indexed-global-scalars-20261009.tar.gz:artifact-counts`: member_bytes=25886662
- `v-indexed-global-scalars-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=9
- `v-indexed-global-scalars-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=25

The extract contains 1,131 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 187 regular files and read 86 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-indexed-global-scalars-20261009.tar.gz.001.csv](v-indexed-global-scalars-20261009.tar.gz.001.csv).
