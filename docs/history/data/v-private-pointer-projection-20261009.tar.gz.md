# v-private-pointer-projection-20261009.tar.gz

Recorded 2026-10-10 from `results/v-private-pointer-projection-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 28,327,936 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Private-pointer raw: `results/v-private-pointer-projection-20261009.tar.gz`
> (focused source/prototype comparison, four regression compilations, exclusions,
> separate KVM logs, baseline rejection, initial static-root diagnostic and tested
> sources/binaries). Compiler source base `a6bd9913`; native image #10, eBPF #108;
> canonical assets referenced only. Admission awaits WK; completed build removed.

Recorded command/input/tool observations:

- `v-type-followup-20261009/host-final-verified/annotated_cell-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `v-type-followup-20261009/host-final-verified/annotated_cell-ir.log`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-type-followup-20261009/host-final-verified/baseline-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-type-followup-20261009/kvm-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-type-followup-20261009/kvm-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-type-followup-20261009/compiler/wk-identity.json.gz`: compiler.loop-counts.so=87d2925b66827b7f2bae5f3d089c838d95b340268aa3b6ecad0076d60f54c0cb
- `v-type-followup-20261009/control-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-type-followup-20261009/control-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-type-followup-20261009/regressions/rcu_expedited_store/lower.log`: {"call_parameters":12,"container_relations":0,"field_accesses":12,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"unused_pointer_operands":2,"user_address_copies":0}
- `v-type-followup-20261009/regressions/rcu_normal_store/lower.log`: pointer_result_abi _parse_integer_fixup_radix
- `v-type-followup-20261009/regressions/rcu_normal_store/lower.log`: {"call_parameters":12,"container_relations":0,"field_accesses":12,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"unused_pointer_operands":2,"user_address_copies":0}

The extract contains 1,696 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 249 regular files and read 120 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-private-pointer-projection-20261009.tar.gz.001.csv](v-private-pointer-projection-20261009.tar.gz.001.csv).
