# v-varargs-fixed-20261010

Recorded 2026-10-10 from `results/v-varargs-fixed-20261010`. Run date 2026-10-10 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

This argument-ABI run records selected Linux code-generation diagnostics and a separate executed variadic fixture. The after variants of unix98_pty_init, vcs_init and chr_dev_init compile past the previous too-many-arguments failures; device_create still fails at device_create_groups_vargs. No Linux-body admission or execution is recorded for these scoped compiler results. The separate fixed-parameter fixture exercises pointer/scalar fixed arguments, integer variadic values, va_start, va_arg, va_copy and repeated initialization through independently verified configure/capture exports. Saved native/eBPF KVM comparisons report matching outputs. The CSV preserves actual source, image/tool facts, host exclusions and residual failures. These fixture observations do not establish arbitrary variadic ABI support or a containing WK delta. This workstream reads saved output only.

Recorded command/input/tool observations:

- `v-varargs-fixed-20261010/host-existing/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `v-varargs-fixed-20261010/host-existing/twice-ir.log`: !21 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-varargs-fixed-20261010/host-existing/late-twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-varargs-fixed-20261010/chr_dev_init-before-codegen.log`: error: kernel-src/drivers/char/mem.c:784:3: in function chr_dev_init i32 (): 0x5693f01adc40: i64 = GlobalAddress<ptr @device_create> 0, kernel-src/drivers/char/mem.c:784:3 too many arguments
- `v-varargs-fixed-20261010/device_create-after-codegen.log`: error: kernel-src/drivers/base/core.c:4492:8: in function device_create ptr (ptr, ptr, ptr, ptr, ptr): 0x6503daa56700: i64 = GlobalAddress<ptr @device_create_groups_vargs> 0, kernel-src/drivers/base/core.c:4492:8 too many arguments
- `v-varargs-fixed-20261010/vcs_init-before-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-varargs-fixed-20261010/vcs_init-before-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":10,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-varargs-fixed-20261010/vcs_init-before-types.log`: pointer_result_abi device_create
- `v-varargs-fixed-20261010/host-fixed/width-6-ir.log`: !76 = !DIDerivedType(tag: DW_TAG_member, name: "result", scope: !70, file: !3, line: 4, baseType: !6, size: 64, offset: 320)
- `v-varargs-fixed-20261010/host-fixed/width-6-ir.log`: !134 = !DILocalVariable(name: "result", scope: !91, file: !3, line: 20, type: !6)
- `v-varargs-fixed-20261010/host-fixed/matching-link.log`: component unit source type mismatch: shared

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 322 regular files and read 212 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-varargs-fixed-20261010.001.csv](v-varargs-fixed-20261010.001.csv).
