# v-abi-shapes-20261011.tar.gz

Recorded 2026-10-10 from `results/v-abi-shapes-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/EMPTY-RECORD-PARAMETERS-20261011.md](../../../experiments/v-verifier/EMPTY-RECORD-PARAMETERS-20261011.md):

> Raw `results/v-abi-shapes-20261011/`, retained as
> `results/v-abi-shapes-20261011.tar.gz`, contains selected units, paired compiler
> snapshots, failed/final checks, emitted objects and complete guest logs.
> Canonical IR, BTF and images remain referenced in place.
> Key data,
> paired returned observations.

Recorded command/input/tool observations:

- `v-abi-shapes-20261011/host-final/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !13, splitDebugInlining: false, nameTableKind: None)
- `v-abi-shapes-20261011/host-final/ir.log`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-abi-shapes-20261011/host-final/empty-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-abi-shapes-20261011/host-final/empty-fragment-refusal.log`: error: <unknown>:0:0: in function v_empty_arguments i64 (ptr, ptr, ptr, ptr, i64, i64, i1): stack arguments are not supported
- `v-abi-shapes-20261011/host-final/empty-fragment-refusal.log`: error: tools/componentizer/idioms/fixtures/scalar_arg_packets.c:54:15: in function __v_scalar_driver i32 (ptr): 0x557a9a77ed60: i64 = GlobalAddress<ptr @v_empty_arguments> 0, tools/componentizer/idioms/fixtures/scalar_arg_packets.c:54:15 too many arguments
- `v-abi-shapes-20261011/host-final/ir.log`: !34 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !28, file: !6, line: 4, baseType: !5, size: 64, offset: 320)
- `v-abi-shapes-20261011/host-final/ir.log`: !93 = distinct !DISubprogram(name: "seven_pointer_result", scope: !6, file: !6, line: 636, type: !94, scopeLine: 637, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !96)
- `v-abi-shapes-20261011/wk-STATUS.md.gz`: U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T222602Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.
- `v-abi-shapes-20261011/preparation/baseline/prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-abi-shapes-20261011/preparation/candidate/prepare.log`: CURSOR_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 863 regular files and read 270 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-abi-shapes-20261011.tar.gz.001.csv](v-abi-shapes-20261011.tar.gz.001.csv).
