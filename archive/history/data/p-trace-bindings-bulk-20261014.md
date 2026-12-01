# p-trace-bindings-bulk-20261014

Recorded 2026-10-10 from `results/p-trace-bindings-bulk-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/trace-bindings-bulk-20261014.md](../../../experiments/p-asm-files/trace-bindings-bulk-20261014.md):

> WK handoff: `.build/p-trace-bindings-bulk-20261014/image`, imageSHA
> `1a673131a445353f2de666662e90f5970b475288385fb250b829fd95f3652083`;
> compiler definition, separate
> capture definition, and
> `.build/p-trace-bindings-bulk-20261014/compiler/types.so` (7adc5a5f1 plus
> only this deferral rule). Checker215e4ffe8. WK owns caller admission.

Recorded command/input/tool observations:

- `p-trace-bindings-bulk-20261014/lowered-after/6358/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/types.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/abi.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/subprograms.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/fences.so -load-pass-plugin=
- `p-trace-bindings-bulk-20261014/lowered-after/6320/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/types.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/abi.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/subprograms.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/fences.so -load-pass-plugin=
- `p-trace-bindings-bulk-20261014/lowered-after/11989/types.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/types.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/abi.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/subprograms.so -load-pass-plugin=/workspaces/repository/.build/wk-busybox-open-scope-20261014T144219Z/fences.so -load-pass-plugin

Observed results (source statements, including failed attempts):

- `p-trace-bindings-bulk-20261014/native-controls.log.gz`: discarded_addressability_module_failed PASS
- `p-trace-bindings-bulk-20261014/native-controls.log.gz`: discarded_addressability_inline_failed PASS
- `p-trace-bindings-bulk-20261014/native-controls.log.gz`: native_inline_exact_graph_source_identity_outer_body_relocation_noop_idempotence PASS
- `p-trace-bindings-bulk-20261014/native-controls.log.gz`: native_inline_opcode_refusal PASS
- `p-trace-bindings-bulk-20261014/native-controls.log.gz`: native_inline_constant_refusal PASS
- `p-trace-bindings-bulk-20261014/lowered-repaired/2989/types.gz`: LLVM ERROR: unresolved indirect call target set before BPF code generation
- `p-trace-bindings-bulk-20261014/lowered-repaired/2989/types.gz`: {"call_parameters":0,"container_argument_contracts":1,"container_relations":0,"field_accesses":9,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":9,"import_prototypes":1,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":1,"koperation_pointer_results":1,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `p-trace-bindings-bulk-20261014/lowered-repaired/2989/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-trace-bindings-bulk-20261014/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/p-trace-bindings-bulk-20261014/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-trace-bindings-bulk-20261014/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-trace-bindings-bulk-20261014/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/tmp/p-trace-bindings-bulk-20261014/lowered-repaired/2989/native.bc", "-o", "/tmp/p-trace-bi

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 204 regular files and read 137 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-trace-bindings-bulk-20261014.001.csv](p-trace-bindings-bulk-20261014.001.csv).
