# v-array-offsets-20261010.tar.gz

Recorded 2026-10-10 from `results/v-array-offsets-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 1,835,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md](../../../experiments/v-verifier/FIXED-ARRAY-BOUNDS-20261010.md):

> CSV extract. Raw:
> `results/v-array-offsets-20261010/`, archived as
> `results/v-array-offsets-20261010.tar.gz`. Only these two Linux functions ran
> through WK's normal compiler stages and required assembly checks; no Linux
> load loop or whole-image round. The completed WK table remains
> `wk-20261010T035509Z`: the cache body rejects for an unbounded signed offset;
> `open_softirq` stops at its callback prototype, addressed by the preceding
> code-value ABI rule. This change addresses its remaining access index.
> The preceding scalar regression repair still awaits WK's next admission delta.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-array-offsets-20261010/failed-host-checks.json`: [0].failure=LLVM fixture function collided with percpu global name; opt returned 1
- `v-array-offsets-20261010/failed-host-checks.json`: [1].failure=second pass inserted another modulo-ten remainder; repeat assertion failed
- `v-array-offsets-20261010/269-after/types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-array-offsets-20261010/269-before/types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-array-offsets-20261010/269-published/types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":2,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-array-offsets-20261010.tar.gz:artifact-counts`: member_bytes=6340417
- `v-array-offsets-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=7
- `v-array-offsets-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=27

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 188 regular files and read 90 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-array-offsets-20261010.tar.gz.001.csv](v-array-offsets-20261010.tar.gz.001.csv).
