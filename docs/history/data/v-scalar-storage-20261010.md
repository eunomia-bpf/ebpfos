# v-scalar-storage-20261010

Recorded 2026-10-10 from `results/v-scalar-storage-20261010`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is v scalar storage 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-scalar-storage-20261010/wk-rows.json`: [0].failed_subprogram=test_taint
- `v-scalar-storage-20261010/wk-rows.json`: [0].own_body_evidence.verdict=rejected
- `v-scalar-storage-20261010/build.log`: tools/componentizer/idioms/fixed_global_array_indices.h:107:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-scalar-storage-20261010/build.log`: tools/componentizer/idioms/fixed_global_array_indices.h:111:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-scalar-storage-20261010/wk-rows.json`: [0].admitted=false
- `v-scalar-storage-20261010/after/4878/logs/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/types.so", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/abi.so", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/fences.so", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/wide-int
- `v-scalar-storage-20261010/after/4878/logs/types.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-scalar-storage-20261010/after/4878/logs/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/sections.so", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/clamp.so", "-load-pass-plugin=/workspaces/repository/results/v-scalar-storage-20261010/compiler-after/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/v-scalar-storage-20261010/after/4878/driver.bc", "-o", "/workspaces/repository/results/v-scalar-storage-20261010/after/4878/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 186 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-scalar-storage-20261010.001.csv](v-scalar-storage-20261010.001.csv).
