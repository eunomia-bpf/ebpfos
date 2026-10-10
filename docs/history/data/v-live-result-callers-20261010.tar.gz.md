# v-live-result-callers-20261010.tar.gz

Recorded 2026-10-10 from `results/v-live-result-callers-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/LIVE-RESULT-CALLERS-20261010.md](../../../experiments/v-verifier/LIVE-RESULT-CALLERS-20261010.md):

> Linux 7.1.8 #10 / four vCPUs; LLVM 18.1.3/BPF v3, verifier limits unchanged.
> Key CSV. Raw:
> `results/v-live-result-callers-20261010.tar.gz`: commands, both objects and
> lowered units, source bodies, actual ABI plugin/loader, identities and complete
> stock logs. Canonical IR/BTF/images and WK prepared IR are referenced in place.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-live-result-callers-20261010/after-types.log`: {"call_parameters":4,"container_relations":0,"field_accesses":5,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":9,"prototypes":0,"read_chain_loads":8,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-live-result-callers-20261010/after-types.log`: pruned_integer_result_abi arg_join_imprecise
- `v-live-result-callers-20261010/after-types.log`: INTEGER_RESULT_ABI fill_from_stack bytes=16
- `v-live-result-callers-20261010/before-types.log`: {"call_parameters":4,"container_relations":0,"field_accesses":5,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":9,"prototypes":0,"read_chain_loads":8,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-live-result-callers-20261010/before-types.log`: INTEGER_RESULT_ABI fill_from_stack bytes=16
- `v-live-result-callers-20261010/identity.json`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 47 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-live-result-callers-20261010.tar.gz.001.csv](v-live-result-callers-20261010.tar.gz.001.csv).
