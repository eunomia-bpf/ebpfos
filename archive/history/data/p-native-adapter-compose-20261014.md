# p-native-adapter-compose-20261014

Recorded 2026-10-10 from `results/p-native-adapter-compose-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native adapter compose 20261014. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-adapter-compose-20261014/lowered-before/11893/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/types.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/abi.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/subprograms.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/fences.so -load-pass-pl
- `p-native-adapter-compose-20261014/lowered-before/13032/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/types.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/abi.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/subprograms.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/fences.so -load-pass-pl
- `p-native-adapter-compose-20261014/lowered-before/12641/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/types.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/abi.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/subprograms.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/fences.so -load-pass-pl

Observed results (source statements, including failed attempts):

- `p-native-adapter-compose-20261014/image/linux-final-link.log.gz`: removed VAR 25541 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=344760 size=24 source_size=24 matches=0
- `p-native-adapter-compose-20261014/image/linux-final-link.log.gz`: removed VAR 25543 __TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=344784 size=24 source_size=24 matches=0
- `p-native-adapter-compose-20261014/export-0.json.gz`: entries[0].status=exported
- `p-native-adapter-compose-20261014/export-3.json.gz`: entries[0].status=exported
- `p-native-adapter-compose-20261014/export-3.json.gz`: entries[1].status=exported
- `p-native-adapter-compose-20261014/lowered-after/12069/types.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":4,"import_prototypes":1,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":1,"koperation_pointer_results":1,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `p-native-adapter-compose-20261014/lowered-after/12069/codegen.gz`: error: kernel-src/mm/mmap.c:809:9: in function mm_get_unmapped_area_vmflags i64 (ptr, i64, i64, i64, ptr): 0x63e41d1e4da0: i64 = GlobalAddress<ptr @arch_get_unmapped_area> 0, kernel-src/mm/mmap.c:809:9 too many arguments
- `p-native-adapter-compose-20261014/lowered-after/12069/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/sections.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T181433Z/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-adapter-compose-20261014/lowered-after/12069/native.bc", "-o", "/tmp/p-native-adap

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 456 regular files and read 288 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-adapter-compose-20261014.001.csv](p-native-adapter-compose-20261014.001.csv).
