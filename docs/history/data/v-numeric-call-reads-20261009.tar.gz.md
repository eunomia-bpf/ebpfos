# v-numeric-call-reads-20261009.tar.gz

Recorded 2026-10-10 from `results/v-numeric-call-reads-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 8,503,296 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Numeric-call read raw: `results/v-numeric-call-reads-20261009.tar.gz`
> (whole-image compiler check, core read comparison, extraction/exclusion tests,
> separate native/eBPF KVM boots, baseline rejection, compiler sources/binaries).
> Compiler base `d46c16d8` plus this rule; other stages frozen from WK `151459`.
> Execution image #108; core-body admission remains pending WK.

Recorded command/input/tool observations:

- `v-numeric-call-reads-20261009/tests-address/returned-caller-first-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-numeric-call-reads-20261009/tests-address/returned-caller-first-ir.log`: !29 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-numeric-call-reads-20261009/tests-address/returned-changed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-numeric-call-reads-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-numeric-call-reads-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-numeric-call-reads-20261009/baseline/bpf-argument-types.log`: {"call_parameters":4,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":2,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-numeric-call-reads-20261009.tar.gz:artifact-counts`: member_bytes=26706058
- `v-numeric-call-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10
- `v-numeric-call-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=27

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,409 regular files and read 424 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-numeric-call-reads-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-call-reads-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-numeric-call-reads-20261009.tar.gz.001.csv](v-numeric-call-reads-20261009.tar.gz.001.csv), [v-numeric-call-reads-20261009.tar.gz.002.csv](v-numeric-call-reads-20261009.tar.gz.002.csv), [v-numeric-call-reads-20261009.tar.gz.003.csv](v-numeric-call-reads-20261009.tar.gz.003.csv).
