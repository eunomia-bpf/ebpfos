# v-singleword-bounds-20261010.tar.gz

Recorded 2026-10-10 from `results/v-singleword-bounds-20261010.tar.gz`. Run date 2026-10-10 (name); lane V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SINGLE-WORD-BOUNDS-CONTROL-20261010.md](../../../experiments/v-verifier/SINGLE-WORD-BOUNDS-CONTROL-20261010.md):

> Key data and archive audit,
> all restricted paired cases.
> Raw: `results/v-singleword-bounds-20261010/`, compressed as
> `results/v-singleword-bounds-20261010.tar.gz`. It retains the initial premature
> constant-fold assertion and the scoped assembly attempt missing the required
> BTF environment. Final compiler stages, host checks and all three KVM guests
> complete. Canonical IR/BTF/images are referenced in place.

Recorded command/input/tool observations:

- `v-singleword-bounds-20261010/source-assembly.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T162136Z/assembly.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T162136Z/kop-bindings.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/.build/v-singleword-bounds-20261010/source/2793.bc -o /workspaces/repository/.build/v-singleword-bounds-20261010/assembly.bc

Observed results (source statements, including failed attempts):

- `v-singleword-bounds-20261010/source-assembly.log`: LLVM ERROR: EBPFOS_TYPE_BTF required for KOperation bindings
- `v-singleword-bounds-20261010/build-offsets.log`: tools/componentizer/idioms/fixed_global_array_indices.h:70:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-singleword-bounds-20261010/build-offsets.log`: tools/componentizer/idioms/fixed_global_array_indices.h:74:7: warning: ignoring return value of function declared with 'nodiscard' attribute [-Wunused-result]
- `v-singleword-bounds-20261010/differential/bpf-kvm.log`: ADMITTED btf=13 functions=2 globals=2 instructions=19
- `v-singleword-bounds-20261010/scope-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-singleword-bounds-20261010/source-assembly.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T162136Z/assembly.so -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T162136Z/kop-bindings.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/.build/v-singleword-bounds-20261010/source/2793.bc -o /workspaces/repository/.build/v-singleword-bounds-20261010/assembly.bc

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 217 regular files and read 99 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-singleword-bounds-20261010.tar.gz.001.csv](v-singleword-bounds-20261010.tar.gz.001.csv).
