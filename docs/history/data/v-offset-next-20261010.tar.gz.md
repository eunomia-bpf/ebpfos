# v-offset-next-20261010.tar.gz

Recorded 2026-10-10 from `results/v-offset-next-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SCALARIZED-ARRAY-ROWS-20261010.md](../../../experiments/v-verifier/SCALARIZED-ARRAY-ROWS-20261010.md):

> LLVM 18.1.3/BPF v3; canonical stock/native Linux 7.1.8 #10, separate eBPF
> execution on #108. Verifier rules and budgets unchanged; no pointer or write
> contract added. Key CSV. Raw:
> `results/v-offset-next-20261010.tar.gz` (hash, size and audit in CSV).
> Canonical IR/BTF/images remain referenced in place; WK alone runs the image.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-offset-next-20261010/generic-console.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-offset-next-20261010/selected-wk-rows.json`: [0].own_body_verdict=rejected
- `v-offset-next-20261010/814-after-final-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-offset-next-20261010/814-after-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-offset-next-20261010/814-before-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-offset-next-20261010/selected-wk-rows.json`: [1].own_body_verdict=rejected
- `v-offset-next-20261010/selected-wk-rows.json`: [2].own_body_verdict=rejected
- `v-offset-next-20261010/selected-wk-rows.json`: [3].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 280 regular files and read 107 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-offset-next-20261010.tar.gz.001.csv](v-offset-next-20261010.tar.gz.001.csv).
