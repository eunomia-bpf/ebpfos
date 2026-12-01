# v-wk-regressions-20261010.tar.gz

Recorded 2026-10-10 from `results/v-wk-regressions-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 43,413,504 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/REGRESSIONS-20261010.md](../../../experiments/v-verifier/REGRESSIONS-20261010.md):

> Raw: `results/v-wk-regressions-20261010/`, retained compressed as
> v-wk-regressions-20261010.tar.gz.
> Key data covers the final checks, isolated
> baselines, earlier control revisions, host tests and incomplete diagnostics.
> The archive retains commands, exact bitcode, images' hashes and full logs.

Recorded command/input/tool observations:

- `v-wk-regressions-20261010/packet-test/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !13, splitDebugInlining: false, nameTableKind: None)
- `v-wk-regressions-20261010/packet-test/ir.log`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-wk-regressions-20261010/packet-test/pointer-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !25, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-wk-regressions-20261010/packet-test/width-link.log`: component unit ABI mismatch: shared
- `v-wk-regressions-20261010/packet-test/baseline.log`: error: <unknown>:0:0: in function seven i64 (i64, i32, i64, i32, i8, i16, i64): stack arguments are not supported
- `v-wk-regressions-20261010/packet-test/units.tsv`: rows=2
- `v-wk-regressions-20261010/packet-test/ir.log`: !34 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !28, file: !6, line: 4, baseType: !5, size: 64, offset: 320)
- `v-wk-regressions-20261010/packet-test/ir.log`: !90 = distinct !DISubprogram(name: "seven_pointer_result", scope: !6, file: !6, line: 269, type: !91, scopeLine: 270, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !93)
- `v-wk-regressions-20261010.tar.gz:artifact-counts`: member_bytes=184467824
- `v-wk-regressions-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=26
- `v-wk-regressions-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=28

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 631 regular files and read 366 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-wk-regressions-20261010.tar.gz.001.csv](v-wk-regressions-20261010.tar.gz.001.csv).
