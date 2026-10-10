# v-nullable-types-20261009.tar.gz

Recorded 2026-10-10 from `results/v-nullable-types-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 17,518,592 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Indexed-read raw: `results/v-nullable-types-20261009.tar.gz` (whole-image LLVM
> checks, core compiler comparisons, extraction/index/exclusion/repeat-pass tests,
> separate native/eBPF KVM boots, baseline negative-offset failure, exact compiler
> sources/binaries and commands). Compiler base `815b5264` plus the two type rules;
> other stages frozen from WK `091650`. Core execution and WK admission increase
> remain unmeasured. Canonical files are referenced only.

Recorded command/input/tool observations:

- `v-nullable-types-20261009/address-regression/returned-caller-first-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-nullable-types-20261009/address-regression/returned-caller-first-ir.log`: !26 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-nullable-types-20261009/address-regression/returned-changed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-nullable-types-20261009/address-regression/bad-link.log`: component unit source type mismatch: root
- `v-nullable-types-20261009/address-regression/read-bad-link.log`: component unit source type mismatch: root
- `v-nullable-types-20261009/address-regression/bad-table.tsv`: rows=2
- `v-nullable-types-20261009/address-regression/bad-units/functions-0.tsv`: rows=2
- `v-nullable-types-20261009/wk-prior-rows.json`: [4].subprogram_verdicts[0].raw_function=__wk_btf_737472736570
- `v-nullable-types-20261009/wk-prior-rows.json`: [4].subprogram_verdicts[0].subprogram=1
- `v-nullable-types-20261009/wk-prior-rows.json`: [4].subprogram_verdicts[0].verdict=rejected

The extract contains 19,361 observation/field/table rows from 62 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,565 regular files and read 502 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-nullable-types-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-nullable-types-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-nullable-types-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-nullable-types-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-nullable-types-20261009.tar.gz.001.csv](v-nullable-types-20261009.tar.gz.001.csv), [v-nullable-types-20261009.tar.gz.002.csv](v-nullable-types-20261009.tar.gz.002.csv), [v-nullable-types-20261009.tar.gz.003.csv](v-nullable-types-20261009.tar.gz.003.csv), [v-nullable-types-20261009.tar.gz.004.csv](v-nullable-types-20261009.tar.gz.004.csv).
