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
- `v-type-views-20261009.tar.gz:artifact-counts`: member_bytes=56010823
- `v-type-views-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=25
- `v-type-views-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=70

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,685 regular files and read 417 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-type-views-20261009/compiler-sources/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-type-views-20261009/compiler-sources/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-type-views-20261009.tar.gz.001.csv](v-type-views-20261009.tar.gz.001.csv), [v-type-views-20261009.tar.gz.002.csv](v-type-views-20261009.tar.gz.002.csv), [v-type-views-20261009.tar.gz.003.csv](v-type-views-20261009.tar.gz.003.csv).
