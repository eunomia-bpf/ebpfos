# v-koperation-readers-20261011.tar.gz

Recorded 2026-10-10 from `results/v-koperation-readers-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md](../../../experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md):

> Raw `results/v-koperation-readers-20261011/` is compressed as
> `results/v-koperation-readers-20261011.tar.gz`, with compiler/header snapshots,
> selected source units, commands, KVM logs, selected WK rows and payload hashes.
> Canonical IR, BTF and images are referenced in place.

Recorded command/input/tool observations:

- `v-koperation-readers-20261011/diagnostics/host-counterfactual/source-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-koperation-readers-20261011/diagnostics/host-counterfactual/source-ir.log`: !12 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-koperation-readers-20261011/diagnostics/host-memory/source-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !10, globals: !18, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-koperation-readers-20261011/diagnostics/host-memory/summary.json`: mismatched_and_offset_callees_excluded=true
- `v-koperation-readers-20261011/initial-license-collision/bpf-object.log`: <unknown>:0: error: symbol 'license' is already defined
- `v-koperation-readers-20261011/MANIFEST.json`: payloads.diagnostics/compiler/tools/componentizer/btf_type_pass.baseline.cpp.size=105807
- `v-koperation-readers-20261011/MANIFEST.json`: payloads.diagnostics/compiler/tools/componentizer/btf_type_pass.baseline.cpp.sha256=4a112205c536681c8cda9b20df7301d0635c6a6c2822439cb53910d1eb6be7e5
- `v-koperation-readers-20261011/MANIFEST.json`: payloads.diagnostics/compiler/tools/componentizer/btf_type_pass.cpp.size=106896
- `v-koperation-readers-20261011/wk-selected-rows.json`: [9].verdict_cache_origin.load_id=20939
- `v-koperation-readers-20261011/wk-selected-rows.json`: [9].verdict_cache_origin.run=/workspaces/repository/results/wk-20261011T081925Z
- `v-koperation-readers-20261011/wk-selected-rows.json`: [9].verdict_cached=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 456 regular files and read 230 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-koperation-readers-20261011.tar.gz.001.csv](v-koperation-readers-20261011.tar.gz.001.csv).
