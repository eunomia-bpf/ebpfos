# v-record-forward-20261009.tar.gz

Recorded 2026-10-10 from `results/v-record-forward-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 15,593,472 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Record-forward raw: `results/v-record-forward-20261009.tar.gz` (`source-check.json`,
> `core-observations.json`, `required-complete/`, `writer-complete/`,
> `differential-final/`, baseline compiler failure, initial diagnostics, compiler
> snapshots and `observations.json`). Core execution and WK admission increase
> remain unmeasured.

Recorded command/input/tool observations:

- `v-record-forward-20261009/after-forward-before-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-record-forward-20261009/alias-diagnostic/const_member-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !19, splitDebugInlining: false, nameTableKind: None)
- `v-record-forward-20261009/alias-diagnostic/const_member-ir.log`: !25 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-record-forward-20261009/baseline/bpf-export-linkage.log`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `v-record-forward-20261009/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-record-forward-20261009/after-v_read_cursor_bits-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-forward-20261009/after-v_read_saved_forward-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-forward-20261009/after-v_read_saved_step-type.log`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-record-forward-20261009.tar.gz:artifact-counts`: member_bytes=45790905
- `v-record-forward-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=218
- `v-record-forward-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26

The extract contains 19,284 observation/field/table rows from 102 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,292 regular files and read 920 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-record-forward-20261009/build-evidence/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-record-forward-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-record-forward-20261009.tar.gz.001.csv](v-record-forward-20261009.tar.gz.001.csv), [v-record-forward-20261009.tar.gz.002.csv](v-record-forward-20261009.tar.gz.002.csv), [v-record-forward-20261009.tar.gz.003.csv](v-record-forward-20261009.tar.gz.003.csv), [v-record-forward-20261009.tar.gz.004.csv](v-record-forward-20261009.tar.gz.004.csv).
