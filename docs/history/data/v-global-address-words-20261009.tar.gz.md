# v-global-address-words-20261009.tar.gz

Recorded 2026-10-10 from `results/v-global-address-words-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 23,891,968 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Global-address-word raw: `results/v-global-address-words-20261009.tar.gz`
> (whole-image LLVM checks and changed-reader comparison, core compiler outputs,
> source-type/exclusion regressions, separate KVM boots, exact source/binary
> snapshots and commands). Initial driver pointer-tag rejection and duplicated-cell
> mismatch are retained. Core execution and WK admission increase remain unmeasured;
> canonical IR/BTF/images are referenced only.

Recorded command/input/tool observations:

- `v-global-address-words-20261009/regression-chains/chains-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !40, splitDebugInlining: false, nameTableKind: None)
- `v-global-address-words-20261009/regression-chains/chains-ir.log`: !85 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-global-address-words-20261009/regression-chains/indices-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !17, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-global-address-words-20261009/after-pack.log`: pointer_result_abi tracefs_failed_creating
- `v-global-address-words-20261009/before-pack.log`: pointer_result_abi tracefs_failed_creating
- `v-global-address-words-20261009/after-pack.log`: pointer_result_abi unpack_to_rootfs
- `v-global-address-words-20261009/after-pack.log`: pointer_result_abi find_link
- `v-global-address-words-20261009/after-pack.log`: pointer_result_abi get_gate_vma
- `v-global-address-words-20261009/wk-prior-rows.json`: [5].subprogram_verdicts[0].raw_function=__wk_btf_6970365f636f6d707265737365645f737472696e67
- `v-global-address-words-20261009/wk-prior-rows.json`: [5].subprogram_verdicts[0].subprogram=1
- `v-global-address-words-20261009/wk-prior-rows.json`: [5].subprogram_verdicts[0].verdict=rejected

The extract contains 16,753 observation/field/table rows from 49 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,089 regular files and read 234 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-global-address-words-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-address-words-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-address-words-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-address-words-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-global-address-words-20261009.tar.gz.001.csv](v-global-address-words-20261009.tar.gz.001.csv), [v-global-address-words-20261009.tar.gz.002.csv](v-global-address-words-20261009.tar.gz.002.csv), [v-global-address-words-20261009.tar.gz.003.csv](v-global-address-words-20261009.tar.gz.003.csv).
