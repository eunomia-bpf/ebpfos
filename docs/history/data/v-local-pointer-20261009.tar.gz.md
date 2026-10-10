# v-local-pointer-20261009.tar.gz

Recorded 2026-10-10 from `results/v-local-pointer-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 12,546,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Local-pointer raw: `results/v-local-pointer-20261009.tar.gz` (direct/chain
> regressions, whole-image preparation/LLVM checks, WK rows, corrected core
> compiler comparison, separate KVM boots and stock logs, baseline stack-argument
> failure, source/compiler snapshots). Dynamic stack pointer-array selection
> still rejects with scalar provenance; the execution control uses two constant
> element loads. Core execution and WK admission delta remain unmeasured.

Recorded command/input/tool observations:

- `v-local-pointer-20261009/host-direct/good-repeat-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-local-pointer-20261009/host-direct/good-repeat-ir.log`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-local-pointer-20261009/host-direct/good-prepared-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-local-pointer-20261009/differential-final.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-local-pointer-20261009/differential-final/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-local-pointer-20261009/differential-final/bpf-argument-types.log`: {"call_parameters":2,"container_relations":0,"field_accesses":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"unused_pointer_operands":0}
- `v-local-pointer-20261009.tar.gz:artifact-counts`: member_bytes=36928808
- `v-local-pointer-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=20
- `v-local-pointer-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=24

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,523 regular files and read 550 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-local-pointer-20261009/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-local-pointer-20261009/compiler-source/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-local-pointer-20261009.tar.gz.001.csv](v-local-pointer-20261009.tar.gz.001.csv), [v-local-pointer-20261009.tar.gz.002.csv](v-local-pointer-20261009.tar.gz.002.csv), [v-local-pointer-20261009.tar.gz.003.csv](v-local-pointer-20261009.tar.gz.003.csv).
