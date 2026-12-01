# proto-atomic-or-retry-collapse-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-atomic-or-retry-collapse-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/atomic-or-retry-collapse/README.md](../../../experiments/proto/atomic-or-retry-collapse/README.md):

> Analysis, admission, shape,
> BTF, sequential cases, concurrent rounds,
> summary, attempts, guests,
> saved WK rows.
> Raw: `results/proto-atomic-or-retry-collapse-20261011/`, compressed and retained.
> Canonical execution attempts fail before any BPF entry executes; only the
> separate L1 run supplies execution evidence. No whole-image batch or timings.

Recorded command/input/tool observations:

- `proto-atomic-or-retry-collapse-20261011/6-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-atomic-or-retry-collapse-20261011/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-atomic-or-retry-collapse-20261011/4-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-atomic-or-retry-collapse-20261011/6-ir.log.gz`: !1560 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !1331, file: !1284, line: 100, baseType: !1561, size: 64, offset: 128)
- `proto-atomic-or-retry-collapse-20261011/6-ir.log.gz`: !4724 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !4711, file: !2908, line: 1318, baseType: !538, size: 8, offset: 392)
- `proto-atomic-or-retry-collapse-20261011/6-ir.log.gz`: !478 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !475, file: !395, line: 625, baseType: !118, size: 64, offset: 128)
- `proto-atomic-or-retry-collapse-20261011/6-ir.log.gz`: !3272 = !DIDerivedType(tag: DW_TAG_member, name: "tailcall_bypass", scope: !3269, file: !2908, line: 1797, baseType: !332, size: 64, offset: 64)
- `proto-atomic-or-retry-collapse-20261011/wk-rows.json.gz`: [1].verdict_cache_origin.load_id=8262
- `proto-atomic-or-retry-collapse-20261011/wk-rows.json.gz`: [1].verdict_cache_origin.run=/workspaces/repository/results/wk-20261010T201109Z
- `proto-atomic-or-retry-collapse-20261011/wk-rows.json.gz`: [1].verdict_cached=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 218 regular files and read 126 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-atomic-or-retry-collapse-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-atomic-or-retry-collapse-20261011/5-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-atomic-or-retry-collapse-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-atomic-or-retry-collapse-20261011/l1-exec/executions/7.csv.gz: some rows disagree with the table header; the CSV records the extent
- proto-atomic-or-retry-collapse-20261011/l1-exec/executions/3.csv.gz: some rows disagree with the table header; the CSV records the extent
- proto-atomic-or-retry-collapse-20261011/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-atomic-or-retry-collapse-20261011/publication-sources/attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-atomic-or-retry-collapse-20261011/publication-sources/guests.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-atomic-or-retry-collapse-20261011.tar.gz.001.csv](proto-atomic-or-retry-collapse-20261011.tar.gz.001.csv).
