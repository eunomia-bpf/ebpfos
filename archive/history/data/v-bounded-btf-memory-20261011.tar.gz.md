# v-bounded-btf-memory-20261011.tar.gz

Recorded 2026-10-10 from `results/v-bounded-btf-memory-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BOUNDED-BTF-MEMORY-20261011.md](../../../experiments/v-verifier/BOUNDED-BTF-MEMORY-20261011.md):

> Key CSV. Raw `results/v-bounded-btf-memory-20261011/`, compressed as `results/v-bounded-btf-memory-20261011.tar.gz`. Only WK's two tag-combination failures, `bpf_dynptr_adjust` and `bpf_dynptr_clone`, were compiled through the frozen `115921Z` stages with the candidate type plugin. Both retain first-argument `bpf_dynptr` + `arg:untrusted`; the candidate changes `arg:nonnull` contracts. Executable bytes match both baselines; clone's other BTF argument changes. No original loads ran. The draft and its generic control/test variant were withdrawn; no new pointer/write contract or per-CPU change remains.

Recorded command/input/tool observations:

- `v-bounded-btf-memory-20261011/host-records/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !40, splitDebugInlining: false, nameTableKind: None)
- `v-bounded-btf-memory-20261011/host-records/ir.log`: !50 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-bounded-btf-memory-20261011/host-records/source-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !40, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-bounded-btf-memory-20261011/bpf_dynptr_adjust/baseline/types.log`: LLVM ERROR: Could not load library '/workspaces/repository/results/v-nonnull-call-proof-20261011/baseline-subprograms.so': /workspaces/repository/results/v-nonnull-call-proof-20261011/baseline-subprograms.so: cannot open shared object file: No such file or directory
- `v-bounded-btf-memory-20261011/bpf_dynptr_adjust/candidate/types.log`: LLVM ERROR: Could not load library '/workspaces/repository/results/v-nonnull-call-proof-20261011/baseline-subprograms.so': /workspaces/repository/results/v-nonnull-call-proof-20261011/baseline-subprograms.so: cannot open shared object file: No such file or directory
- `v-bounded-btf-memory-20261011/bpf_dynptr_adjust/baseline-corrected/types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-bounded-btf-memory-20261011/scoped-summary.json`: [1].baseline.element_count=null
- `v-bounded-btf-memory-20261011/scoped-summary.json`: [1].candidate.element_count=null
- `v-bounded-btf-memory-20261011/summary.json`: newly_admitted_claim=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 302 regular files and read 151 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-bounded-btf-memory-20261011.tar.gz.001.csv](v-bounded-btf-memory-20261011.tar.gz.001.csv).
