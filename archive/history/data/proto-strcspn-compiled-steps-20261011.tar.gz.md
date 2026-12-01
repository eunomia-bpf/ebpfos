# proto-strcspn-compiled-steps-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-strcspn-compiled-steps-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/strcspn-compiled-steps/README.md](../../../experiments/proto/archive/loops/strcspn-compiled-steps/README.md):

> **What it teaches.** Nested source loops can become independently verified
> compiled steps without a finite string-length bound. Carrying cursor PHIs
> alone is insufficient: an outer header's loaded values and the first reject
> byte must survive inner-header resumption. A pending result carries no source
> answer. This is a scoped compiler experiment, not a WK fix, BPF execution,
> runtime cost measurement, typed kernel pointer-authority proof or completed
> same-CPU re-entry runtime.
>
> **Raw path.** `results/proto-strcspn-compiled-steps-20261011/`, including all
> host failures, seven stock loads and four native KVM runs, compressed.
> Analysis and adjacent CSVs retain the key measurements.
>
> Reproduce the final form with:

Recorded command/input/tool observations:

- `proto-strcspn-compiled-steps-20261011/attempt-3/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-strcspn-compiled-steps-20261011/attempt-3/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-strcspn-compiled-steps-20261011/attempt-3/1-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-strcspn-compiled-steps-20261011/attempt-3/wk-row.json.gz`: failed_subprogram=strcspn
- `proto-strcspn-compiled-steps-20261011/attempt-3/wk-row.json.gz`: own_body_evidence.verdict=rejected
- `proto-strcspn-compiled-steps-20261011/extract-attempt4.log.gz`: "summary": [
- `proto-strcspn-compiled-steps-20261011/extract-attempt4.log.gz`: "processed": 143,
- `proto-strcspn-compiled-steps-20261011/extract-attempt4.log.gz`: "verdict": "infinite_loop",
- `proto-strcspn-compiled-steps-20261011/extract.log.gz`: "verdict": "admitted",
- `proto-strcspn-compiled-steps-20261011/extract.log.gz`: "processed": 199,
- `proto-strcspn-compiled-steps-20261011/extract.log.gz`: "processed": 247,

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 411 regular files and read 257 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-strcspn-compiled-steps-20261011/publication-files.json.gz: scalar experiments/proto/archive/loops/strcspn-compiled-steps/cases.csv too large for a key-data record
- proto-strcspn-compiled-steps-20261011/attempt-3/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-compiled-steps-20261011/attempt-3/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-compiled-steps-20261011/attempt-3/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-compiled-steps-20261011/attempt-3/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-compiled-steps-20261011/attempt-3/native/0.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-compiled-steps-20261011/attempt-4/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-compiled-steps-20261011/attempt-4/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

21 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-strcspn-compiled-steps-20261011.tar.gz.001.csv](proto-strcspn-compiled-steps-20261011.tar.gz.001.csv).
