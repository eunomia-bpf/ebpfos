# v-type-views-20261009.tar.gz

Recorded 2026-10-10 from `results/v-type-views-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 21,786,624 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Writer/read-view raw: `results/v-type-views-20261009.tar.gz`
> (whole-image LLVM checks, exact compiler snapshots, WK prior rows, core compiler
> and linked-call comparisons, declaration/read/writer regressions, separate KVM
> boots and stock logs). Core execution and WK admission increase remain unmeasured.

Recorded command/input/tool observations:

- `v-type-views-20261009/after-forward-before-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-type-views-20261009/before-forward-before-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-type-views-20261009/core-calls-before.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/v-type-views-20261009/compiler/subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/.build/v-type-views-20261009/core/before/linked.bc -o /workspaces/repository/.build/v-type-views-20261009/core/before/checked.bc

Observed results (source statements, including failed attempts):

- `v-type-views-20261009/compiler-sources/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `v-type-views-20261009/compiler-sources/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `v-type-views-20261009/after-types.log`: {"call_parameters":8663,"container_relations":74,"field_accesses":87463,"fixed_memory_equalities":0,"forward_enums":4,"global_storage_roots":7089,"import_prototypes":0,"integer_pointer_values":3176,"koperation_pointer_results":0,"loop_pointer_values":844,"pointer_exchanges":0,"pointer_values":120371,"prototypes":214,"read_chain_loads":11632,"same_object_pointer_differences":35,"unused_pointer_operands":365,"user_address_copies":5}
- `v-type-views-20261009/after-v_read_cursor_bits-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-type-views-20261009/after-v_read_cursor_view-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-type-views-20261009/writers/typed-ir.log`: !488 = distinct !DISubprogram(name: "tagged_result", scope: !3, file: !3, line: 49, type: !190, scopeLine: 49, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !489, annotations: !491)
- `v-type-views-20261009/writers/typed-ir.log`: !497 = distinct !DISubprogram(name: "type_owned_result", scope: !3, file: !3, line: 50, type: !498, scopeLine: 50, flags: DIFlagPrototyped | DIFlagAllCallsDescribed, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2, retainedNodes: !503)
- `v-type-views-20261009/writers/typed.log`: {"call_parameters":20,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":40,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}

The extract contains 16,277 observation/field/table rows from 68 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,685 regular files and read 416 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-type-views-20261009/compiler-sources/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-views-20261009/compiler-sources/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-views-20261009/compiler-sources/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-views-20261009/compiler-sources/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-type-views-20261009.tar.gz.001.csv](v-type-views-20261009.tar.gz.001.csv), [v-type-views-20261009.tar.gz.002.csv](v-type-views-20261009.tar.gz.002.csv), [v-type-views-20261009.tar.gz.003.csv](v-type-views-20261009.tar.gz.003.csv).
