# u-packet-wk-integration-20261010.tar.gz

Recorded 2026-10-10 from `results/u-packet-wk-integration-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/STATUS.md](../../archive/experiments/u-imports/STATUS.md):

> Packet integration: WK trial `033216` retained old packet SHA `c9720afb`; it does not test the repair. Scoped replay with `035509`’s recipe and rebuilt SHA `32997c40` emits both (384/80-byte stack). Two-row diagnostic extract; commands/identities/logs: `results/u-packet-wk-integration-20261010.tar.gz`, retained `summary.json`. Completed WK independently confirms **221/1,061 emitted instructions**; unresolved `__trace_define_field` / `arch_irq_stat_cpu` prevent named-body verification. Subtraction/SHA rules postdate that frozen round; next WK snapshot pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-packet-wk-integration-20261010/event_trace_init_fields.types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":1,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-packet-wk-integration-20261010/event_trace_init_fields.types.log`: void_result_abi event_trace_init_fields
- `u-packet-wk-integration-20261010/show_stat.types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":29,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":8,"import_prototypes":7,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":7,"prototypes":0,"read_chain_loads":31,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-packet-wk-integration-20261010/summary.json`: identity.compiler.loop-counts.so=6f386daf1b377bdc4678c6f12dc596dd8e0ab4036bf27a819d909b5943c60de3
- `u-packet-wk-integration-20261010.tar.gz:artifact-counts`: regular_files=15
- `u-packet-wk-integration-20261010.tar.gz:artifact-counts`: member_bytes=83513

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 15 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [u-packet-wk-integration-20261010.tar.gz.001.csv](u-packet-wk-integration-20261010.tar.gz.001.csv).
