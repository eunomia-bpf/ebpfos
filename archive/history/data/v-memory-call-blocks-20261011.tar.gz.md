# v-memory-call-blocks-20261011.tar.gz

Recorded 2026-10-10 from `results/v-memory-call-blocks-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/DIRECT-CALL-EXPORTS-20261011.md](../../../experiments/v-verifier/DIRECT-CALL-EXPORTS-20261011.md):

> Key CSV, 8,192 case rows: raw `results/v-memory-call-blocks-20261011/`, compressed as `results/v-memory-call-blocks-20261011.tar.gz`. Includes scoped commands/logs, final host controls, frozen compiler/plugins, executed artifacts, guest/verifier logs and artifact equality. Canonical IR/BTF/images referenced in place. Targets come from WK `052645Z`'s function table and argument-ABI cluster; WK alone measures full admission/closure deltas.

Recorded command/input/tool observations:

- `v-memory-call-blocks-20261011/direct-host/control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-memory-call-blocks-20261011/direct-host/control-ir.log`: !18 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-memory-call-blocks-20261011/host/control-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-memory-call-blocks-20261011/baseline-codegen.log`: error: kernel-src/drivers/base/property.c:1445:10: in function fwnode_connection_find_match ptr (ptr, ptr, ptr, ptr): 0x5aea413a8cc0: i64 = GlobalAddress<ptr @fwnode_devcon_matches> 0, kernel-src/drivers/base/property.c:1445:10 too many arguments
- `v-memory-call-blocks-20261011/sysctl-writers-baseline-codegen.log`: error: kernel-src/fs/proc/proc_sysctl.c:1385:2: in function __register_sysctl_table ptr (ptr, ptr, ptr, i64): 0x5f97f3537a10: i64 = GlobalAddress<ptr @init_header> 0, kernel-src/fs/proc/proc_sysctl.c:1385:2 too many arguments
- `v-memory-call-blocks-20261011/candidate-types.log`: pointer_result_abi fwnode_connection_find_match
- `v-memory-call-blocks-20261011/candidate-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-memory-call-blocks-20261011/matches-candidate-types.log`: pointer_result_abi fwnode_graph_get_remote_port_parent
- `v-memory-call-blocks-20261011/matches-candidate-types.log`: LLVM ERROR: unresolved indirect call target set before BPF code generation
- `v-memory-call-blocks-20261011/matches-candidate-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":3,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":9,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,462 regular files and read 415 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-memory-call-blocks-20261011/compiler/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-call-blocks-20261011/compiler/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-memory-call-blocks-20261011.tar.gz.001.csv](v-memory-call-blocks-20261011.tar.gz.001.csv), [v-memory-call-blocks-20261011.tar.gz.002.csv](v-memory-call-blocks-20261011.tar.gz.002.csv), [v-memory-call-blocks-20261011.tar.gz.003.csv](v-memory-call-blocks-20261011.tar.gz.003.csv).
