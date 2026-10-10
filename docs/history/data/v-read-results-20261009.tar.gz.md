# v-read-results-20261009.tar.gz

Recorded 2026-10-10 from `results/v-read-results-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 15,765,504 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Returned-read-view raw: `results/v-read-results-20261009.tar.gz` (whole-image
> LLVM checks, core compiler comparisons, caller-fact/module-order/extraction
> regressions, separate KVM boots and stock logs, exact source/binary snapshots).
> Compiler base `8b49eaef` plus this rule; other stages frozen from WK `091650`.
> Core execution and WK admission increase remain unmeasured; canonical files are
> referenced only. The KVM execution image is the separately identified #108 image.

Recorded command/input/tool observations:

- `v-read-results-20261009/address-regression/returned-described.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-read-results-20261009/address-regression/returned-described.log`: !19 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-read-results-20261009/address-regression/returned-extracted-identity-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-read-results-20261009/whole-after-pack.log`: pointer_result_abi tracefs_failed_creating
- `v-read-results-20261009/address-regression.log`: {"positive_cases": 20, "excluded_cases": 37, "read_address_argument_type_checks": true, "idempotent": true, "pointer_result_and_source_prototype_retained": true, "prepared_reader_slot_retained_and_body_rechecked": true, "ignored_forwarding_propagates_in_either_module_order_and_rechecks_bodies": true, "read_forwarding_declarations_retained_and_changed_bodies_rechecked": true, "extracted_logical_abi_preserved": true, "linker_refuses_pointer_record_mismatch": true, "callback_table_source_prototype_preserved": true, "unused_argument_linker_refuses_pointer_record_mismatch": true, "unused_call_preserves_operand_effects": true, "returned_v
- `v-read-results-20261009/whole-after-pack.log`: pointer_result_abi unpack_to_rootfs
- `v-read-results-20261009/whole-after-pack.log`: pointer_result_abi find_link
- `v-read-results-20261009/whole-after-pack.log`: pointer_result_abi get_gate_vma
- `v-read-results-20261009.tar.gz:artifact-counts`: member_bytes=44356639
- `v-read-results-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=13
- `v-read-results-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,544 regular files and read 490 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-read-results-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-results-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-read-results-20261009.tar.gz.001.csv](v-read-results-20261009.tar.gz.001.csv), [v-read-results-20261009.tar.gz.002.csv](v-read-results-20261009.tar.gz.002.csv), [v-read-results-20261009.tar.gz.003.csv](v-read-results-20261009.tar.gz.003.csv), [v-read-results-20261009.tar.gz.004.csv](v-read-results-20261009.tar.gz.004.csv).
