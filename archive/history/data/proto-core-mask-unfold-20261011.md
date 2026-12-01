# proto-core-mask-unfold-20261011

Recorded 2026-10-10 from `results/proto-core-mask-unfold-20261011`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/core-mask-unfold/README.md](../../../experiments/proto/archive/loops/core-mask-unfold/README.md):

> Analysis, comparison data,
> guest identities, layout, transformation.
> Five adjacent CSVs retain the small key data. Raw:
> `results/proto-core-mask-unfold-20261011/`, compressed logs, objects, source
> snapshots and work archives; failed execution attempts remain. Canonical
> IR/BTF/images were read in place; no whole-image compilation/load batch.

Recorded command/input/tool observations:

- `proto-core-mask-unfold-20261011/unfold-clean-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-core-mask-unfold-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-core-mask-unfold-20261011/unfold-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-core-mask-unfold-20261011/unfold-build.log.gz`: experiments/proto/archive/loops/core-mask-unfold/unfold.cpp:23:10: error: no member named 'size' in 'llvm::LoopInfo'
- `proto-core-mask-unfold-20261011/unfold-build.log.gz`: experiments/proto/archive/loops/core-mask-unfold/unfold.cpp:74:106: error: no member named 'size' in 'llvm::LoopInfo'
- `proto-core-mask-unfold-20261011/differential-corrected-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-core-mask-unfold-20261011/differential-corrected-serial.log.gz`: PROTO_RESULTS_END
- `proto-core-mask-unfold-20261011/serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-core-mask-unfold-20261011/publication-sources/analysis.md.gz`: closure gain, or a performance result. Source-derived unfolding can be
- `proto-core-mask-unfold-20261011/publication-sources/analysis.md.gz`: considered alongside independently verified function splitting when small
- `proto-core-mask-unfold-20261011/publication-sources/analysis.md.gz`: Raw objects, full logs, serial streams, both failed comparison archives,

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 124 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-core-mask-unfold-20261011/publication-sources/differential.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-core-mask-unfold-20261011/publication-sources/guests.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-core-mask-unfold-20261011.001.csv](proto-core-mask-unfold-20261011.001.csv).
