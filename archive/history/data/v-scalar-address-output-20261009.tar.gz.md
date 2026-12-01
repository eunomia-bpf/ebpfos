# v-scalar-address-output-20261009.tar.gz

Recorded 2026-10-10 from `results/v-scalar-address-output-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 22,495,232 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Scalar-address-output raw: `results/v-scalar-address-output-20261009.tar.gz`
> (whole-image compiler comparisons, map compiler outputs, WK rows, focused
> exclusions, separate KVM boots, initial diagnostics, exact sources/binaries).
> Type/argument source base `fa93af72` plus this rule; other stages frozen from
> WK `181325`, execution image #108. Kernel admission and earlier regression
> recovery await WK; canonical files referenced only.

Recorded command/input/tool observations:

- `v-scalar-address-output-20261009/focused-final/baseline-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !8, splitDebugInlining: false, nameTableKind: None)
- `v-scalar-address-output-20261009/focused-final/baseline-ir.log`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-scalar-address-output-20261009/focused-final/source-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !8, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-scalar-address-output-20261009/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-scalar-address-output-20261009/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-scalar-address-output-20261009/prepared-differential/bpf-argument-types.log`: {"call_parameters":22,"container_relations":0,"field_accesses":5,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":6,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-scalar-address-output-20261009/prepared-differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=22 instructions=163
- `v-scalar-address-output-20261009/prepared-differential/stock-verifier.log`: processed 267 insns (limit 1000000) max_states_per_insn 1 total_states 14 peak_states 14 mark_read 0
- `v-scalar-address-output-20261009.tar.gz:artifact-counts`: member_bytes=59567976
- `v-scalar-address-output-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=9
- `v-scalar-address-output-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=25

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,766 regular files and read 310 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-scalar-address-output-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-scalar-address-output-20261009.tar.gz.001.csv](v-scalar-address-output-20261009.tar.gz.001.csv), [v-scalar-address-output-20261009.tar.gz.002.csv](v-scalar-address-output-20261009.tar.gz.002.csv), [v-scalar-address-output-20261009.tar.gz.003.csv](v-scalar-address-output-20261009.tar.gz.003.csv), [v-scalar-address-output-20261009.tar.gz.004.csv](v-scalar-address-output-20261009.tar.gz.004.csv), [v-scalar-address-output-20261009.tar.gz.005.csv](v-scalar-address-output-20261009.tar.gz.005.csv).
