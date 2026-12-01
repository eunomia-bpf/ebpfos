# v-code-forwarding-20261010

Recorded 2026-10-10 from `results/v-code-forwarding-20261010`. Run date 2026-10-10 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v code forwarding 20261010. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `v-code-forwarding-20261010/host-2/fixed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)
- `v-code-forwarding-20261010/host-2/fixed-ir.log`: !31 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-code-forwarding-20261010/host-2/source-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !12, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-code-forwarding-20261010/baseline-scopes/14892/codegen.log`: error: <unknown>:0:0: in function __kernfs_create_file ptr (ptr, ptr, i16, i32, i32, i64, ptr, ptr, ptr, ptr): stack arguments are not supported
- `v-code-forwarding-20261010/baseline-scopes/3086/codegen.log`: error: <unknown>:0:0: in function proc_get_long i32 (ptr, ptr, ptr, ptr, ptr, ptr): stack arguments are not supported
- `v-code-forwarding-20261010/irq-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-code-forwarding-20261010/baseline-scopes/14892/types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-code-forwarding-20261010/compiler-source/migrate/README.md`: match 768 cases per caller, including complete post-states and invalid requests.
- `v-code-forwarding-20261010/compiler-source/migrate/README.md`: reverse projections,224 invalid extent/null/overlap requests and80
- `v-code-forwarding-20261010/compiler-source/migrate/README.md`: invalid requests with unchanged target. The report independently reconstructs

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

This snapshot contains code-pointer forwarding preparation, host fixture comparisons and selected Linux compilation scopes. The [CSV](v-code-forwarding-20261010.001.csv) and following page preserve host comparison fields and scope diagnostics. The generic host comparison reports matching cases; the Linux baseline diagnostics include unsupported stack arguments. Saved compiler-source documentation is input context, not evidence that its described workloads ran here. The unresolved copied-table formats remain explicit extraction limits below, so the raw is retained. No whole-kernel admission or guest execution gain follows from this snapshot.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 828 regular files and read 111 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-code-forwarding-20261010/compiler-source/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-code-forwarding-20261010/compiler-source/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-code-forwarding-20261010.001.csv](v-code-forwarding-20261010.001.csv), [v-code-forwarding-20261010.002.csv](v-code-forwarding-20261010.002.csv).

The V workstream subsequently archived the completed experiment. Its [archive record](v-code-forwarding-20261010.tar.gz.md) includes the later native/eBPF fixture and Linux compilation diagnostics; this directory record keeps its earlier inspection snapshot. Current raw availability is recorded in the inventory.
