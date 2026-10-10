# v-read-uses-20261009.tar.gz

Recorded 2026-10-10 from `results/v-read-uses-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 30,588,928 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Bitwise-read raw: `results/v-read-uses-20261009.tar.gz` (whole-image LLVM
> checks, selected WK failure, frozen compiler stages, core before/after code,
> host exclusions and separate native/eBPF KVM boots/verifier logs). The first
> driver attempt failed raw map-pointer arithmetic; the executed comparison gets
> address bits through a compiled field-reader export. The atomic-read exclusion
> is LLVM-only because LLVM 18 BPF cannot select its unchanged atomic load.
> Preparation retains the same 692 writer descriptions; checked-read totals are
> 5,671 versus 5,654, not admission counts.

Recorded command/input/tool observations:

- `v-read-uses-20261009/slot-regression/atomic-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !17, splitDebugInlining: false, nameTableKind: None)
- `v-read-uses-20261009/slot-regression/atomic-ir.log`: !25 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-read-uses-20261009/slot-regression/atomic-original-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !17, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-read-uses-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-read-uses-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-read-uses-20261009/baseline/bpf-argument-types.log`: {"call_parameters":10,"container_relations":0,"field_accesses":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_values":0,"prototypes":0,"read_chain_loads":15,"same_object_pointer_differences":0,"unused_pointer_operands":0}
- `v-read-uses-20261009.tar.gz:artifact-counts`: member_bytes=77548654
- `v-read-uses-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=22
- `v-read-uses-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 917 regular files and read 168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-read-uses-20261009/build-evidence/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-uses-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-read-uses-20261009.tar.gz.001.csv](v-read-uses-20261009.tar.gz.001.csv), [v-read-uses-20261009.tar.gz.002.csv](v-read-uses-20261009.tar.gz.002.csv), [v-read-uses-20261009.tar.gz.003.csv](v-read-uses-20261009.tar.gz.003.csv).
