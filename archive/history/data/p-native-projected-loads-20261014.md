# p-native-projected-loads-20261014

Recorded 2026-10-10 from `results/p-native-projected-loads-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-projected-loads-20261014.md](../../../experiments/p-asm-files/native-projected-loads-20261014.md):

> WK image `.build/p-native-binding-bulk-20261014/scalar-loads/image`,
> SHA`4ea1f49743d1fa91ad0416fbde4f357a0a3cb17691cf9fad0efe69ca2d5d062b`;
> compiler definition,
> capture definition.
> V retains caller types;SC retains indirect/code-value closure.
> Compressed raw `results/p-native-projected-loads-20261014/` retains commands,
> controls, original-body/prototype checks, compiler pairs and KVM output.
> Initial nonmatching member attempts remain diagnostic failures, superseded by
> the recorded retained-member replay. P keeps two real build roots; queued image
> inputs remain available and raw is retained after publication. After push,
> 338MiB of this step’s intermediates retire; the handoff files and complete
> native machine object retain their exact hashes.

Recorded command/input/tool observations:

- `p-native-projected-loads-20261014/scalar-load-family-final/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-projected-loads-20261014/registry-and-family/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-projected-loads-20261014/machine-symbols.log.gz`: 00000000000006a8 d TRACE_SYSTEM_MR_MEMORY_FAILURE
- `p-native-projected-loads-20261014/machine-symbols.log.gz`: 00000000000000f0 d TRACE_SYSTEM____GFP_NOFAIL_BIT
- `p-native-projected-loads-20261014/3-actual-member-export.log.gz`: "reason": "unsupported original/source ABI",
- `p-native-projected-loads-20261014/3-export.log.gz`: "reason": "unsupported original/source ABI",
- `p-native-projected-loads-20261014/control-export.log.gz`: "reason": "incomplete scalar-load projection or contracted/unsupported formal",
- `p-native-projected-loads-20261014/lowered-after/3232/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/types.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/wide-integers.so", "-passes=ebpf
- `p-native-projected-loads-20261014/lowered-after/3232/types.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":15,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":1,"global_storage_roots":1,"import_prototypes":2,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":18,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_ad
- `p-native-projected-loads-20261014/lowered-after/3232/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-native-record-abi-20261014/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-native-projected-loads-20261014/lowered-after/3232/native.bc", "-o", "/tmp/p-native-projected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 193 regular files and read 127 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-projected-loads-20261014.001.csv](p-native-projected-loads-20261014.001.csv).
