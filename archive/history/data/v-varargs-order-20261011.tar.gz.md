# v-varargs-order-20261011.tar.gz

Recorded 2026-10-10 from `results/v-varargs-order-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/VARARGS-PREPARATION-20261011.md](../../../experiments/v-verifier/VARARGS-PREPARATION-20261011.md):

> Key CSV, paired hexadecimal outputs. Raw `results/v-varargs-order-20261011/`, compressed as `results/v-varargs-order-20261011.tar.gz`, retains frozen compilers, scoped stages, controls, publication audit and complete guest/verifier logs. Canonical IR/BTF/images stayed in place; WK alone runs the whole image.

Recorded command/input/tool observations:

- `v-varargs-order-20261011/final-host-memory/variadic-control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-varargs-order-20261011/final-host-memory/variadic-control-ir.log`: !18 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-varargs-order-20261011/final-host-memory/control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-varargs-order-20261011/final-tty-baseline-codegen.log`: error: kernel-src/drivers/tty/tty_io.c:3662:12: in function tty_init i32 (): 0x56d30b461bd0: i64 = GlobalAddress<ptr @__ebpfos_direct_varargs_device_create_with_groups> 0, kernel-src/drivers/tty/tty_io.c:3662:12 too many arguments
- `v-varargs-order-20261011/vty-addressed-baseline-codegen.log`: error: kernel-src/drivers/tty/vt/vt.c:3955:12: in function vty_init i32 (ptr): 0x64844b260d20: i64 = GlobalAddress<ptr @__ebpfos_direct_varargs_device_create_with_groups> 0, kernel-src/drivers/tty/vt/vt.c:3955:12 too many arguments
- `v-varargs-order-20261011/tty-baseline-types.log`: pointer_result_abi device_create_with_groups
- `v-varargs-order-20261011/tty-baseline-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":5,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-varargs-order-20261011/vty-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-varargs-order-20261011/final-vtconsole-candidate-types.log`: void_result_abi vtconsole_class_init
- `v-varargs-order-20261011/final-vtconsole-candidate-types.log`: pointer_result_abi __kmalloc_cache_noprof
- `v-varargs-order-20261011/final-vtconsole-candidate-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":6,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":7,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,213 regular files and read 957 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-varargs-order-20261011/baseline-compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-varargs-order-20261011/baseline-compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-varargs-order-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-varargs-order-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-varargs-order-20261011.tar.gz.001.csv](v-varargs-order-20261011.tar.gz.001.csv), [v-varargs-order-20261011.tar.gz.002.csv](v-varargs-order-20261011.tar.gz.002.csv), [v-varargs-order-20261011.tar.gz.003.csv](v-varargs-order-20261011.tar.gz.003.csv), [v-varargs-order-20261011.tar.gz.004.csv](v-varargs-order-20261011.tar.gz.004.csv), [v-varargs-order-20261011.tar.gz.005.csv](v-varargs-order-20261011.tar.gz.005.csv), [v-varargs-order-20261011.tar.gz.006.csv](v-varargs-order-20261011.tar.gz.006.csv).
