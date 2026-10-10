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
- `v-nullable-types-20261009.tar.gz:artifact-counts`: member_bytes=51783814
- `v-nullable-types-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=14
- `v-nullable-types-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26

The extract contains 19,399 observation/field/table rows from 63 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,565 regular files and read 503 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-nullable-types-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-nullable-types-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-nullable-types-20261009.tar.gz.001.csv](v-nullable-types-20261009.tar.gz.001.csv), [v-nullable-types-20261009.tar.gz.002.csv](v-nullable-types-20261009.tar.gz.002.csv), [v-nullable-types-20261009.tar.gz.003.csv](v-nullable-types-20261009.tar.gz.003.csv), [v-nullable-types-20261009.tar.gz.004.csv](v-nullable-types-20261009.tar.gz.004.csv).
