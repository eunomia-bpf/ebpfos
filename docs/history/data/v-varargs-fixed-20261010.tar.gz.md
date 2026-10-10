# v-varargs-fixed-20261010.tar.gz

Recorded 2026-10-10 from `results/v-varargs-fixed-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md](../../../experiments/v-verifier/VARARGS-FIXED-SCALARS-20261010.md):

> CSV. Raw
> `results/v-varargs-fixed-20261010/`, compressed as
> `results/v-varargs-fixed-20261010.tar.gz`. `scoped-summary.json`,
> `scoped-commands.json` and four pairs of extracted Linux units cover only
> touched functions. WK's saved compile errors and completed `073245` rows
> remain the whole-image evidence. No separate full run or Linux load loop.

Recorded command/input/tool observations:

- `v-varargs-fixed-20261010/host-existing/consumer-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-varargs-fixed-20261010/host-existing/consumer-ir.log`: !9 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-varargs-fixed-20261010/host-existing/fixed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-varargs-fixed-20261010/chr_dev_init-before-codegen.log`: error: kernel-src/drivers/char/mem.c:784:3: in function chr_dev_init i32 (): 0x5693f01adc40: i64 = GlobalAddress<ptr @device_create> 0, kernel-src/drivers/char/mem.c:784:3 too many arguments
- `v-varargs-fixed-20261010/device_create-after-codegen.log`: error: kernel-src/drivers/base/core.c:4492:8: in function device_create ptr (ptr, ptr, ptr, ptr, ptr): 0x6503daa56700: i64 = GlobalAddress<ptr @device_create_groups_vargs> 0, kernel-src/drivers/base/core.c:4492:8 too many arguments
- `v-varargs-fixed-20261010/chr_dev_init-after-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-varargs-fixed-20261010/chr_dev_init-after-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":9,"import_prototypes":32,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-varargs-fixed-20261010/chr_dev_init-after-types.log`: pointer_result_abi mem_devnode
- `v-varargs-fixed-20261010/wk-18590-types.log`: pointer_result_abi device_create_groups_vargs
- `v-varargs-fixed-20261010/wk-18590-types.log`: pointer_result_abi device_create
- `v-varargs-fixed-20261010/wk-18590-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":7,"prototypes":0,"read_chain_loads":4,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 829 regular files and read 409 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-varargs-fixed-20261010.tar.gz.001.csv](v-varargs-fixed-20261010.tar.gz.001.csv).
