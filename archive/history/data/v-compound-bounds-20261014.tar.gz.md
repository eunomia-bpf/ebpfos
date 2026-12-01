# v-compound-bounds-20261014.tar.gz

Recorded 2026-10-10 from `results/v-compound-bounds-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/COMPOUND-BOUNDS-20261014.md](../../../experiments/v-verifier/COMPOUND-BOUNDS-20261014.md):

> Raw: `results/v-compound-bounds-20261014/` (compressed logs, objects and `checks.tar.gz`). LLVM 18.1.3, BPF v3; final L1 image `e70313e3d79c`, separate native oracle `b068d04e3e74`. Earlier L1 `533673dfcfd0` reproduced the guard gain before its shared image was retired. Failed setup/guard attempts remain, including native-triple skipped reads, missing image and a differential that omitted the production table pass (170 mismatches). Corrected production lowering and the emitted BTF name give the passing final differential. Host controls: 128 pointer + 932 range checks, 384 packed-pointer comparisons/four exclusions; diagnostics only. No new operation, verifier/kernel/per-CPU change or whole-image batch.

Recorded command/input/tool observations:

- `v-compound-bounds-20261014/differential-target/bpf-instructions.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-compound-bounds-20261014/candidate/assembly.so -load-pass-plugin /workspaces/repository/.build/v-compound-bounds-20261014/candidate/kop-bindings.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/.build/v-compound-bounds-20261014/differential-target/bpf.bc -o /workspaces/repository/.build/v-compound-bounds-20261014/differential-target/instructions.bc
- `v-compound-bounds-20261014/differential-target-final/bpf-instructions.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-compound-bounds-20261014/candidate/assembly.so -load-pass-plugin /workspaces/repository/.build/v-compound-bounds-20261014/candidate/kop-bindings.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/.build/v-compound-bounds-20261014/differential-target-final/bpf.bc -o /workspaces/repository/.build/v-compound-bounds-20261014/differential-target-final/instructions.bc

Observed results (source statements, including failed attempts):

- `v-compound-bounds-20261014/differential-final/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-compound-bounds-20261014/differential-final/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-compound-bounds-20261014/differential-final/bpf-argument-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":13,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-compound-bounds-20261014/differential-final/stock-verifier.log.gz`: R4 invalid mem access 'scalar'
- `v-compound-bounds-20261014/differential-final/stock-verifier.log.gz`: processed 34 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `v-compound-bounds-20261014/differential-production-named/bpf-argument-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":13,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-compound-bounds-20261014/differential-production-named/stock-verifier.log.gz`: processed 378 insns (limit 1000000) max_states_per_insn 4 total_states 36 peak_states 26 mark_read 0
- `v-compound-bounds-20261014/differential-production-named/bpf-kvm.log.gz`: ADMITTED btf=13 functions=2 globals=2 instructions=217

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 153 regular files and read 119 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-compound-bounds-20261014/key.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-compound-bounds-20261014.tar.gz.001.csv](v-compound-bounds-20261014.tar.gz.001.csv).
