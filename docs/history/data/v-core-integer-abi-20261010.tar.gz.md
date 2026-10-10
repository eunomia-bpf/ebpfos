# v-core-integer-abi-20261010.tar.gz

Recorded 2026-10-10 from `results/v-core-integer-abi-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/INTEGER-ABI-CORE-20261010.md](../../../experiments/v-verifier/INTEGER-ABI-CORE-20261010.md):

> Key CSV. Raw:
> `results/v-core-integer-abi-20261010.tar.gz`: eight scoped compiler command/log
> sets, source units, emitted objects, paired-prototype checks and actual tool
> binaries. Every archived file was checked against its manifest; archive size
> and SHA-256 are in the CSV. Frozen tools are referenced from
> `results/v-offset-next-20261010.tar.gz`; canonical IR/BTF/images remain in
> place. LLVM 18.1.3 targets BPF v3. No full-image run or verifier change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-core-integer-abi-20261010/13459-before/codegen.log`: error: kernel-src/fs/inode.c:2841:3: in function inode_set_ctime_current void (ptr, ptr): only small returns supported
- `v-core-integer-abi-20261010/13461-before/codegen.log`: error: kernel-src/fs/inode.c:2779:2: in function inode_set_ctime_to_ts { i64, i64 } (ptr, i64, i64): aggregate returns are not supported
- `v-core-integer-abi-20261010/13459-after/types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":8,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":4,"import_prototypes":6,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-core-integer-abi-20261010/13459-after/types.log`: INTEGER_RESULT_ABI inode_set_ctime_current bytes=16
- `v-core-integer-abi-20261010/13459-after/types.log`: INTEGER_RESULT_ABI timestamp_truncate bytes=16
- `v-core-integer-abi-20261010/wk-selected.json`: [2].own_body_verdict=not_compiled
- `v-core-integer-abi-20261010/wk-selected.json`: [3].admitted=false
- `v-core-integer-abi-20261010/wk-selected.json`: [3].own_body_verdict=not_compiled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 124 regular files and read 63 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-core-integer-abi-20261010.tar.gz.001.csv](v-core-integer-abi-20261010.tar.gz.001.csv).
