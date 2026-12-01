# v-compound-bounds-20261014

Recorded 2026-10-10 from `results/v-compound-bounds-20261014`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v compound bounds 20261014. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-compound-bounds-20261014/differential-final/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-compound-bounds-20261014/differential-final/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-compound-bounds-20261014/differential-final/bpf-argument-types.log`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":13,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-compound-bounds-20261014/differential-materialized/stock-verifier.log`: R5 invalid mem access 'scalar'
- `v-compound-bounds-20261014/differential-materialized/stock-verifier.log`: processed 39 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `v-compound-bounds-20261014/differential-corrected/native-source.log`: invalid scalar argument mask: 1:63

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 65 regular files and read 48 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-compound-bounds-20261014.001.csv](v-compound-bounds-20261014.001.csv).
