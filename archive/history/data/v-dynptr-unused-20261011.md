# v-dynptr-unused-20261011

Recorded 2026-10-10 from `results/v-dynptr-unused-20261011`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v dynptr unused 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-dynptr-unused-20261011/failed-static-build.log`: /usr/bin/ld: failed to set dynamic section sizes: bad value
- `v-dynptr-unused-20261011/failed-static-build.log`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `v-dynptr-unused-20261011/wk-identity.json`: compiler.loop-counts.so=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `v-dynptr-unused-20261011/wk-row.json`: admitted=False
- `v-dynptr-unused-20261011/wk-row.json`: own_body_verdict=not_checked
- `v-dynptr-unused-20261011/differential/bpf-argument-types.log`: {"call_parameters":6,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":1,"user_address_copies":0}
- `v-dynptr-unused-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=5 globals=5 instructions=90
- `v-dynptr-unused-20261011/differential/stock-verifier.log`: processed 85 insns (limit 1000000) max_states_per_insn 0 total_states 5 peak_states 5 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 49 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-dynptr-unused-20261011.001.csv](v-dynptr-unused-20261011.001.csv).
