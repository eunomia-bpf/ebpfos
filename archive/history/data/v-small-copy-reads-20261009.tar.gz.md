# v-small-copy-reads-20261009.tar.gz

Recorded 2026-10-10 from `results/v-small-copy-reads-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 14,192,640 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Small-copy raw: `results/v-small-copy-reads-20261009.tar.gz` (original Linux
> function compiler comparison, focused extraction/optimization/exclusion tests,
> separate native/eBPF KVM logs, baseline codegen failure, initial driver diagnostic,
> commands and tested binaries). Other stages frozen from WK `212020`; type binary
> from the reader-register repair. Native image #10, eBPF image #108. Core admission
> awaits WK; canonical IR/BTF/images referenced only. Completed workstream build removed.

Recorded command/input/tool observations:

- `v-type-cluster-20261009/copy-tests-final/callback_result-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-type-cluster-20261009/copy-tests-final/changed-prepared-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-type-cluster-20261009/copy-tests-final/changed-prepared-ir.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-type-cluster-20261009/wk-ip6-181325.json`: failed_subprogram=ip6_compressed_string
- `v-type-cluster-20261009/wk-ip6-181325.json`: own_body_evidence.verdict=rejected
- `v-type-cluster-20261009/control-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-type-cluster-20261009/wk-ip6-181325.json`: admitted=false
- `v-small-copy-reads-20261009.tar.gz:artifact-counts`: member_bytes=34591269
- `v-small-copy-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=26
- `v-small-copy-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=9

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 198 regular files and read 101 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-small-copy-reads-20261009.tar.gz.001.csv](v-small-copy-reads-20261009.tar.gz.001.csv).
