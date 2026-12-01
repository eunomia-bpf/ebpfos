# v-record-array-20261010.tar.gz

Recorded 2026-10-10 from `results/v-record-array-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

This completed archive follows the earlier host-only preparation record. Scoped stock KVM loads repair the two canonical record-array readers mpc_ioapic_id and mpc_ioapic_addr, whose old objects reproduce negative-offset rejections. Their diagnostic entries were never executed. Separate native/eBPF KVM fixture pairs match the record fields/state through independently safe compiled exports. Host controls preserve excluded pointer/store/partial/dynamic cases, repeat behavior and unchanged native lowering. Earlier wrong prepared-function selections and a loaded fixture with zero BPF executions remain visible; only the corrected emitted-name run supplies the differential observations. Full WK attribution remains pending.

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md](../../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md):

> CSV. Raw `results/v-record-array-20261010/`, retained as `results/v-record-array-20261010.tar.gz`: `stock/` has both readers' before/after logs, `generic-final/` the separate guest comparison, and `derived/` the scoped inputs, executed artifacts and frozen compilers. Canonical IR/BTF/images were read in place. Only these two Linux readers were loaded, and their diagnostic entries were never executed; WK alone measures the whole image.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-record-array-20261010/generic-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-record-array-20261010/wk-selected-rows.json`: [0].own_body_verdict=rejected
- `v-record-array-20261010/baseline-2185-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-array-20261010/baseline-2186-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-array-20261010/candidate-2185-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-array-20261010/wk-selected-rows.json`: [6].admitted=false
- `v-record-array-20261010/wk-selected-rows.json`: [7].own_body_verdict=rejected
- `v-record-array-20261010/wk-selected-rows.json`: [7].admitted=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 257 regular files and read 107 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-record-array-20261010.tar.gz.001.csv](v-record-array-20261010.tar.gz.001.csv).

Published [experiment analysis](../../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md) and [experiment CSV](../../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.csv) retain the measured scope and earlier failures.
