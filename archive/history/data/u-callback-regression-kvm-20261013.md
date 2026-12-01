# u-callback-regression-kvm-20261013

Recorded 2026-10-10 from `results/u-callback-regression-kvm-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u callback regression kvm 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `u-callback-regression-kvm-20261013/null-types.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/types.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/abi.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/arg-packets.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/subprograms.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/fences.so -load-pass-plugin=/workspaces/repository/.build/wk-who

Observed results (source statements, including failed attempts):

- `u-callback-regression-kvm-20261013/null-types.log.gz`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `u-callback-regression-kvm-20261013/tnum-context-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-inte
- `u-callback-regression-kvm-20261013/tnum-context-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-callback-regression-kvm-20261013/bpf_mprog_pos_after-final-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-inte
- `u-callback-regression-kvm-20261013/fixture-types.attempt1.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/types.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/abi.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/fences.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/wide-integers.so", "-passes=ebpfos-bpf-fences,ebpfos-wide-inte
- `u-callback-regression-kvm-20261013/fixture-types.attempt1.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-callback-regression-kvm-20261013/fixture-idioms.attempt1.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-callback-regression-kvm/loop-counts.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/sections.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261013T140427Z/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/u-callback-regression-kvm/fixture-source.bc", "-o", "/workspaces/repository/.build/u-callback-reg

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 198 regular files and read 169 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-callback-regression-kvm-20261013.001.csv](u-callback-regression-kvm-20261013.001.csv).
