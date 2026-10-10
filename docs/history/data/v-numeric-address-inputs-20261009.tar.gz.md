# v-numeric-address-inputs-20261009.tar.gz

Recorded 2026-10-10 from `results/v-numeric-address-inputs-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 15,036,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Numeric-only input raw: `results/v-numeric-address-inputs-20261009.tar.gz`
> (whole-image LLVM checks, core compiler comparison, extraction/exclusion tests,
> separate KVM boots, baseline rejection, compiler sources/binaries and commands).
> Compiler base `6db9c4d8` plus this rule; other stages frozen from WK `151459`,
> with the existing `480d7d97` call-contract repair. Execution image #108.
> Core admission and new-rule admission awaits WK; no separate image load loop.

Recorded command/input/tool observations:

- `v-numeric-address-inputs-20261009/numeric-tests/equal-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-numeric-address-inputs-20261009/numeric-tests/erased-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-numeric-address-inputs-20261009/numeric-tests/erased-ir.log`: !15 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-numeric-address-inputs-20261009/wk-prior-core-row.json`: failed_subprogram=__lookup_mnt
- `v-numeric-address-inputs-20261009/wk-prior-core-row.json`: own_body_evidence.verdict=rejected
- `v-numeric-address-inputs-20261009/wk-prior-core-row.json`: admitted=false
- `v-numeric-address-inputs-20261009/wk-prior-core-row.json`: own_body_admitted=false
- `v-numeric-address-inputs-20261009/initial-void-differential/bpf-argument-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":8,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":3,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":11,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-numeric-address-inputs-20261009/initial-void-differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=5 instructions=142
- `v-numeric-address-inputs-20261009/initial-void-differential/stock-verifier.log`: processed 307 insns (limit 1000000) max_states_per_insn 1 total_states 14 peak_states 14 mark_read 0

The extract contains 27,169 observation/field/table rows from 60 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,062 regular files and read 505 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-numeric-address-inputs-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-address-inputs-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-address-inputs-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-address-inputs-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-address-inputs-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-address-inputs-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-address-inputs-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-numeric-address-inputs-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-numeric-address-inputs-20261009.tar.gz.001.csv](v-numeric-address-inputs-20261009.tar.gz.001.csv), [v-numeric-address-inputs-20261009.tar.gz.002.csv](v-numeric-address-inputs-20261009.tar.gz.002.csv), [v-numeric-address-inputs-20261009.tar.gz.003.csv](v-numeric-address-inputs-20261009.tar.gz.003.csv), [v-numeric-address-inputs-20261009.tar.gz.004.csv](v-numeric-address-inputs-20261009.tar.gz.004.csv), [v-numeric-address-inputs-20261009.tar.gz.005.csv](v-numeric-address-inputs-20261009.tar.gz.005.csv).
