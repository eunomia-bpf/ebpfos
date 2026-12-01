# v-code-prototype-20261010.tar.gz

Recorded 2026-10-10 from `results/v-code-prototype-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 44,986,368 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/v-verifier/CODE-PROTOTYPES-20261010.md](../../../experiments/v-verifier/CODE-PROTOTYPES-20261010.md):

> Raw: `results/v-code-prototype-20261010/`, retained compressed as
> v-code-prototype-20261010.tar.gz.
> Key CSV records candidates, verdicts, failures,
> counts and image/compiler identities. Derived inputs, exact binaries, objects,
> commands and guest logs are retained; canonical IR/BTF/images were referenced
> in place.

Recorded command/input/tool observations:

- `v-code-prototype-20261010/host-code/fixed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !9, splitDebugInlining: false, nameTableKind: None)
- `v-code-prototype-20261010/host-code/fixed-ir.log`: !28 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-code-prototype-20261010/host-code-complete/caller-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-code-prototype-20261010/focused/focused-kvm.log`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `v-code-prototype-20261010/focused/focused-kvm.log`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `v-code-prototype-20261010/focused/dl_server_init-baseline-lower.log`: {"call_parameters":1,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-code-prototype-20261010/focused/dl_server_init-fixed-lower.log`: {"call_parameters":1,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-code-prototype-20261010.tar.gz:artifact-counts`: member_bytes=81173071
- `v-code-prototype-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=6
- `v-code-prototype-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=20

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 634 regular files and read 292 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-code-prototype-20261010.tar.gz.001.csv](v-code-prototype-20261010.tar.gz.001.csv).
