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
- `v-global-address-words-20261009.tar.gz:artifact-counts`: member_bytes=62696434
- `v-global-address-words-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26
- `v-global-address-words-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=13

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,089 regular files and read 235 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-global-address-words-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-address-words-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-global-address-words-20261009.tar.gz.001.csv](v-global-address-words-20261009.tar.gz.001.csv), [v-global-address-words-20261009.tar.gz.002.csv](v-global-address-words-20261009.tar.gz.002.csv), [v-global-address-words-20261009.tar.gz.003.csv](v-global-address-words-20261009.tar.gz.003.csv).
