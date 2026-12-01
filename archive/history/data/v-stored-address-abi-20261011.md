# v-stored-address-abi-20261011

Recorded 2026-10-10 from `results/v-stored-address-abi-20261011`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/STORED-ADDRESS-ABI-20261011.md](../../../experiments/v-verifier/STORED-ADDRESS-ABI-20261011.md):

> Raw `results/v-stored-address-abi-20261011/` is retained compressed as
> `results/v-stored-address-abi-20261011.tar.gz`; digest is in the CSV. It retains
> the initial 14-instruction rejection and the old/new plugin-order controls.
> Rebuilding both helper consumers fixes the mixed snapshot. The rule adds no
> pointer, ownership or write contract; canonical inputs remain in place.

Recorded command/input/tool observations:

- `v-stored-address-abi-20261011/host/returned-described.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-stored-address-abi-20261011/host/returned-described.log`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-stored-address-abi-20261011/host/returned-extracted-identity-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-stored-address-abi-20261011/host.log`: {"positive_cases": 25, "excluded_cases": 37, "read_address_argument_type_checks": true, "idempotent": true, "pointer_result_and_source_prototype_retained": true, "prepared_reader_slot_retained_and_body_rechecked": true, "ignored_forwarding_propagates_in_either_module_order_and_rechecks_bodies": true, "read_forwarding_declarations_retained_and_changed_bodies_rechecked": true, "extracted_logical_abi_preserved": true, "linker_refuses_pointer_record_mismatch": true, "callback_table_source_prototype_preserved": true, "unused_argument_linker_refuses_pointer_record_mismatch": true, "unused_call_preserves_operand_effects": true, "returned_v
- `v-stored-address-abi-20261011/final-host.log`: {"positive_cases": 25, "excluded_cases": 38, "read_address_argument_type_checks": true, "idempotent": true, "pointer_result_and_source_prototype_retained": true, "prepared_reader_slot_retained_and_body_rechecked": true, "ignored_forwarding_propagates_in_either_module_order_and_rechecks_bodies": true, "read_forwarding_declarations_retained_and_changed_bodies_rechecked": true, "extracted_logical_abi_preserved": true, "linker_refuses_pointer_record_mismatch": true, "callback_table_source_prototype_preserved": true, "unused_argument_linker_refuses_pointer_record_mismatch": true, "unused_call_preserves_operand_effects": true, "returned_v
- `v-stored-address-abi-20261011/dynptr-candidate-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":3,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-stored-address-abi-20261011/insn_init-candidate-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-stored-address-abi-20261011/coherent-differential.log`: {"entry": "store_address_value", "paired_cases": 8192, "differences": 0, "distinct_results": 8000}
- `v-stored-address-abi-20261011/initial-differential/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-stored-address-abi-20261011/initial-differential/stock-verifier.log`: Caller passes invalid args into func#1 ('__wk_btf_73746f72655f616464726573735f76616c7565')
- `v-stored-address-abi-20261011/initial-differential/stock-verifier.log`: processed 14 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,351 regular files and read 1,325 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-stored-address-abi-20261011.001.csv](v-stored-address-abi-20261011.001.csv), [v-stored-address-abi-20261011.002.csv](v-stored-address-abi-20261011.002.csv).
