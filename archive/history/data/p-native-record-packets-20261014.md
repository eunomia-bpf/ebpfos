# p-native-record-packets-20261014

Recorded 2026-10-10 from `results/p-native-record-packets-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-record-packets-20261014.md](../../../experiments/p-asm-files/native-record-packets-20261014.md):

> Compressed raw: `results/p-native-record-packets-20261014/`. Adjacent callers, interfaces, prototypes, counts, registrations.

Recorded command/input/tool observations:

- `p-native-record-packets-20261014/registry-and-record-packets/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-record-packets-20261014/lowered-after/12633/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so -load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so -load-pass-plugin=/w

Observed results (source statements, including failed attempts):

- `p-native-record-packets-20261014/machine-symbols.log.gz`: 00000000000006a8 d TRACE_SYSTEM_MR_MEMORY_FAILURE
- `p-native-record-packets-20261014/machine-symbols.log.gz`: 00000000000000f0 d TRACE_SYSTEM____GFP_NOFAIL_BIT
- `p-native-record-packets-20261014/memory-export.json.gz`: entries[0].status=exported
- `p-native-record-packets-20261014/retained-family-packet.json.gz`: entries[0].status=exported
- `p-native-record-packets-20261014/mmap-export.json.gz`: entries[0].reason=no native body in member
- `p-native-record-packets-20261014/lowered-after/12285/types.gz`: pointer_result_abi __vmalloc_node_noprof
- `p-native-record-packets-20261014/lowered-after/12285/types.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":1,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `p-native-record-packets-20261014/lowered-after/12285/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-record-packets-20261014/lowered-after/12285/native.bc", "-o", "/tmp/p-native-record-pa

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 127 regular files and read 93 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-record-packets-20261014.001.csv](p-native-record-packets-20261014.001.csv).
