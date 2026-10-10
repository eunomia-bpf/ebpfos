# v-cursor-offset-results-20261009.tar.gz

Recorded 2026-10-10 from `results/v-cursor-offset-results-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 13,975,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Cursor-result raw: `results/v-cursor-offset-results-20261009.tar.gz`
> (`core-summary.json`, whole-image LLVM logs, cursor/extraction/linking regressions,
> `differential-final-after/`, earlier KVM failures, source/compiler snapshots).
> Compiler base `66db43fe` plus this rule; other stages frozen from WK `091650`.
> Core execution and WK admission delta are unmeasured. No separate whole-image
> load loop ran; canonical files are referenced only.

Recorded command/input/tool observations:

- `v-cursor-offset-results-20261009/current-regression/callee-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-cursor-offset-results-20261009/current-regression/caller-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-cursor-offset-results-20261009/current-regression/original-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !13, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-cursor-offset-results-20261009/after-pack.log`: pointer_result_abi tracefs_failed_creating
- `v-cursor-offset-results-20261009/before-pack.log`: pointer_result_abi tracefs_failed_creating
- `v-cursor-offset-results-20261009/after-__v_scalar_driver-type.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":1,"unused_pointer_operands":0,"user_address_copies":0}
- `v-cursor-offset-results-20261009/after-control-prepare.log`: CURSOR_RESULT_CONTRACTS functions=CURSOR_RESULT_ABI v_cursor_outputs argument=0 bytes=17
- `v-cursor-offset-results-20261009/after-pack.log`: pointer_result_abi unpack_to_rootfs
- `v-cursor-offset-results-20261009/wk-partial-type-regressions.json`: [1].verdict=rejected
- `v-cursor-offset-results-20261009/wk-partial-type-regressions.json`: [2].verdict=rejected
- `v-cursor-offset-results-20261009/wk-partial-type-regressions.json`: [3].verdict=rejected

The extract contains 7,034 observation/field/table rows from 42 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 450 regular files and read 215 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-cursor-offset-results-20261009.tar.gz.001.csv](v-cursor-offset-results-20261009.tar.gz.001.csv).
