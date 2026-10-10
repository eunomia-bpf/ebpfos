# v-integer-record-abi-20261009.tar.gz

Recorded 2026-10-10 from `results/v-integer-record-abi-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 9,359,360 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Integer-record raw: `results/v-integer-record-abi-20261009.tar.gz` (two core
> compiler comparisons, four regression compilations, focused layout/linking
> checks, separate KVM logs, baseline rejection, frontend ABI diagnostic and
> tested sources/binaries). LLVM 18.1.3; native image #10, eBPF image #108;
> canonical assets referenced only. Admission awaits WK; completed build removed.

Recorded command/input/tool observations:

- `v-next-type-20261009/host-final/packed-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-next-type-20261009/host-final/packed-ir.log`: !12 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-next-type-20261009/host-final/twice-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-next-type-20261009/host-final/mismatch-link.log`: component unit source type mismatch: shared
- `v-next-type-20261009/host-final/record-mismatch-link.log`: component unit source type mismatch: shared
- `v-next-type-20261009/core-20794-baseline-types.log`: pointer_result_abi string
- `v-next-type-20261009/core-20794-baseline-types.log`: pointer_result_abi string_nocheck
- `v-next-type-20261009/core-20794-baseline-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-next-type-20261009/regressions/rcu_normal_store/lower.log`: {"call_parameters":12,"container_relations":0,"field_accesses":12,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"unused_pointer_operands":2,"user_address_copies":0}
- `v-next-type-20261009/regressions/rcu_expedited_store/lower.log`: pointer_result_abi _parse_integer_fixup_radix
- `v-next-type-20261009/regressions/rcu_expedited_store/lower.log`: {"call_parameters":12,"container_relations":0,"field_accesses":12,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"unused_pointer_operands":2,"user_address_copies":0}

The extract contains 1,553 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 285 regular files and read 127 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-integer-record-abi-20261009.tar.gz.001.csv](v-integer-record-abi-20261009.tar.gz.001.csv).
