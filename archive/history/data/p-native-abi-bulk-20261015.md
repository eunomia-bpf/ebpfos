# p-native-abi-bulk-20261015

Recorded 2026-10-10 from `results/p-native-abi-bulk-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-abi-bulk-20261015.md](../../../experiments/p-asm-files/native-abi-bulk-20261015.md):

> WK image: `.build/p-native-binding-bulk-20261014/abi-bulk/image` (`5b663475275d`);
> compiler definition, capture list.
> Same selected prepared source and frozen caller compiler/support in both arms.
> Compressed raw: `results/p-native-abi-bulk-20261015/`, including initial fixture
> refusals and unchanged final outputs after tightening annotation handling.

Recorded command/input/tool observations:

- `p-native-abi-bulk-20261015/registry-and-array-abi/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-abi-bulk-20261015/lowered-after/11960/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/types.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/abi.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/arg-packets.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/subprograms.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/fences.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/wide-integers.so -passes=ebpfos-bpf-fences,ebpfos-wide-integers,eb
- `p-native-abi-bulk-20261015/lowered-after/11381/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/types.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/abi.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/arg-packets.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/subprograms.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/fences.so -load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/wide-integers.so -passes=ebpfos-bpf-fences,ebpfos-wide-integers,eb

Observed results (source statements, including failed attempts):

- `p-native-abi-bulk-20261015/machine-symbols.log.gz`: 00000000000006a8 d TRACE_SYSTEM_MR_MEMORY_FAILURE
- `p-native-abi-bulk-20261015/machine-symbols.log.gz`: 00000000000000f0 d TRACE_SYSTEM____GFP_NOFAIL_BIT
- `p-native-abi-bulk-20261015/machine-symbols.log.gz`: 0000000000000790 d TRACE_SYSTEM_THERMAL_TRIP_PASSIVE
- `p-native-abi-bulk-20261015/machine-symbols.log.gz`: 00000000000001f0 d TRACE_SYSTEM_XDP_PASS
- `p-native-abi-bulk-20261015/lowered-after/12832/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/types.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/abi.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/arg-packets.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/subprograms.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/fences.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-object-types,ebpfos-abi-debug,ebpfos-scalar-arg-packets,ebpfos-component-subprog
- `p-native-abi-bulk-20261015/lowered-after/12832/types.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":3,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":4,"import_prototypes":0,"indexed_object_arguments":0,"initializer_witnesses":0,"instruction_reader_contracts":0,"integer_pointer_values":1,"koperation_pointer_results":1,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":3,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_poin
- `p-native-abi-bulk-20261015/lowered-after/12832/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/loop-counts.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/sections.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/clamp.so", "-load-pass-plugin=/tmp/p-native-abi-bulk-20261015/compiler-after/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-abi-bulk-20261015/lowered-after/12832/native.bc", "-o", "/tmp/p-native-abi-bulk-20261015/lowered-after/12832/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 131 regular files and read 101 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-abi-bulk-20261015/native-original-calling-convention.json.gz: scalar output too large for a key-data record

CSV extracts: [p-native-abi-bulk-20261015.001.csv](p-native-abi-bulk-20261015.001.csv).
