# v-forward-reads-20261009.tar.gz

Recorded 2026-10-10 from `results/v-forward-reads-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 23,080,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Forwarded-read raw: `results/v-forward-reads-20261009.tar.gz` (whole-image LLVM
> checks, WK core rows and frozen stages, core comparisons, host exclusions,
> separate native/eBPF KVM boots and stock verifier logs). Preparation retains
> 3,278 read-profile changes, including five removed after complete graph checks;
> these are not admissions. The three core
> bodies still compile in both versions. Regression expectations from the two
> preceding rules are corrected; actual 32-bit address steps remain excluded.

Recorded command/input/tool observations:

- `v-forward-reads-20261009/chains-final/chains-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !33, splitDebugInlining: false, nameTableKind: None)
- `v-forward-reads-20261009/chains-final/chains-ir.log`: !67 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-forward-reads-20261009/chains-final-2/chains-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !33, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-forward-reads-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-forward-reads-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-forward-reads-20261009/after-v_read_forwarded_chain-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_values":0,"prototypes":0,"read_chain_loads":2,"same_object_pointer_differences":0,"unused_pointer_operands":0}
- `v-forward-reads-20261009/after-v_read_forwarded_leaf-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0}
- `v-forward-reads-20261009/after-v_read_scalar_forwarded-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0}
- `v-forward-reads-20261009.tar.gz:artifact-counts`: member_bytes=65425912
- `v-forward-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=29
- `v-forward-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,196 regular files and read 320 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-forward-reads-20261009/build-evidence/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-forward-reads-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-forward-reads-20261009.tar.gz.001.csv](v-forward-reads-20261009.tar.gz.001.csv), [v-forward-reads-20261009.tar.gz.002.csv](v-forward-reads-20261009.tar.gz.002.csv), [v-forward-reads-20261009.tar.gz.003.csv](v-forward-reads-20261009.tar.gz.003.csv).
