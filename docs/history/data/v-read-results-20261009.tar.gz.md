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
- `v-read-results-20261009/initial-differential-after/bpf-register-abi.log`: pointer_result_abi v_read_incoming_view
- `v-read-results-20261009/initial-differential-after/bpf-register-abi.log`: pointer_result_abi v_read_member_view
- `v-read-results-20261009/initial-differential-after/stock-verifier.log`: processed 187 insns (limit 1000000) max_states_per_insn 1 total_states 16 peak_states 16 mark_read 0

The extract contains 21,368 observation/field/table rows from 67 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,544 regular files and read 489 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-read-results-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-results-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-results-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-results-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-read-results-20261009.tar.gz.001.csv](v-read-results-20261009.tar.gz.001.csv), [v-read-results-20261009.tar.gz.002.csv](v-read-results-20261009.tar.gz.002.csv), [v-read-results-20261009.tar.gz.003.csv](v-read-results-20261009.tar.gz.003.csv), [v-read-results-20261009.tar.gz.004.csv](v-read-results-20261009.tar.gz.004.csv).
