# p-native-assembly-frontier-20261014

Recorded 2026-10-10 from `results/p-native-assembly-frontier-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native assembly frontier 20261014. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-native-assembly-frontier-20261014/assembly-build.log.gz`: /workspaces/repository/.build/p-native-assembly-frontier-20261014/sources/plan/asm_direction_flag.h:266:12: error: duplicate case value 'read_register'
- `p-native-assembly-frontier-20261014/assembly-build.log.gz`: /workspaces/repository/.build/p-native-assembly-frontier-20261014/sources/plan/asm_direction_flag.h:266:42: error: duplicate case value 'write_register'
- `p-native-assembly-frontier-20261014/assembly-build.log.gz`: In file included from /workspaces/repository/.build/p-native-assembly-frontier-20261014/sources/plan/x86_ir_pass.cpp:32:
- `p-native-assembly-frontier-20261014/lowered-after/2738/types.gz`: pointer_result_abi copy_process
- `p-native-assembly-frontier-20261014/lowered-after/2738/types.gz`: {"call_parameters":2,"container_argument_contracts":0,"container_relations":0,"field_accesses":206,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":5,"import_prototypes":2,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":3,"koperation_pointer_results":1,"loop_pointer_values":2,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":258,"prototypes":0,"read_chain_loads":5,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_
- `p-native-assembly-frontier-20261014/lowered-after/2738/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-assembly-frontier-20261014/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-assembly-frontier-20261014/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-assembly-frontier-20261014/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-assembly-frontier-20261014/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-assembly-frontier-20261014/lowered-after/2738/native.bc", "-o", "/tmp/p-native-assembly-fronti

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 132 regular files and read 90 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-assembly-frontier-20261014.001.csv](p-native-assembly-frontier-20261014.001.csv).
