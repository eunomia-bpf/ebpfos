# proto-gcd-source-bound-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-gcd-source-bound-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/gcd-source-bound/README.md](../../../experiments/proto/archive/loops/gcd-source-bound/README.md):

> Raw: `results/proto-gcd-source-bound-20261011/`, compressed and retained.
> Fourteen adjacent CSVs (37,184 bytes) retain counts, verdicts, selected inputs,
> loop shapes, function sizes, named independent checks and failed attempts. No whole-image
> batch, timing study, product edit, native callee in BPF or verifier change.

Recorded command/input/tool observations:

- `proto-gcd-source-bound-20261011/3-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-gcd-source-bound-20261011/4-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-gcd-source-bound-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-gcd-source-bound-20261011/publication.json.gz`: experiments/proto/archive/loops/gcd-source-bound/failed-examples.csv=attempt,id,kind,a,b,oracle,full_fast,full_slow,fast,unfold,outline,outlined_unfold,bad,short_unfold_bad,reference_visits,potential_violations attempt-2,2307,u8-grid,9,3,3,3,3,3,9,3,9,1,1,2,0 attempt-2,2310,u8-grid,9,6,3,3,3,3,9,3,9,1,1,2,0 attempt-2,2316,u8-grid,9,12,3,3,3,3,9,3,9,1,1,2,0 attempt-2,2319,u8-grid,9,15,3,3,3,3,9,3,9,1,1,3,0 attempt-2,2325,u8-grid,9,21,3,3,3,3,9,3,9,1,1,3,0 attempt-2,2328,u8-grid,9,24,3,3,3,3,9,3,9,1,1,2,0 attempt-2,2334,u8-grid,9,30,3,3,3,3,9,3,9,1,1,3,0 attempt-2,2337,u8-grid,9,33,3,3,3,3,9,3,9,1,1,3,0 attempt-2,2343,u8-grid,9,39,3,3,3,3,9,3,9,1,1
- `proto-gcd-source-bound-20261011/publication.json.gz`: experiments/proto/archive/loops/gcd-source-bound/failed-native.csv=attempt,variant,cases,mismatches,raw attempt-2,full_fast,112257,0,/workspaces/repository/results/proto-gcd-source-bound-20261011/attempt-2/native/0.csv.gz attempt-2,full_slow,112257,0,/workspaces/repository/results/proto-gcd-source-bound-20261011/attempt-2/native/0.csv.gz attempt-2,fast,112257,0,/workspaces/repository/results/proto-gcd-source-bound-20261011/attempt-2/native/0.csv.gz attempt-2,unfold,112257,18581,/workspaces/repository/results/proto-gcd-source-bound-20261011/attempt-2/native/0.csv.gz attempt-2,outline,112257,0,/workspaces/repository/results/proto-gcd-source-bound-2
- `proto-gcd-source-bound-20261011/stock-interrupted-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-gcd-source-bound-20261011/stock-retry-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-gcd-source-bound-20261011/stock-retry-serial.log.gz`: PROTO_RESULTS_END
- `proto-gcd-source-bound-20261011/extract.log.gz`: "processed": 200,
- `proto-gcd-source-bound-20261011/extract.log.gz`: "message": "infinite loop detected at insn 30",
- `proto-gcd-source-bound-20261011/extract.log.gz`: "processed": 2385,

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 298 regular files and read 194 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-gcd-source-bound-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-gcd-source-bound-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-gcd-source-bound-20261011/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-gcd-source-bound-20261011/publication.json.gz: scalar experiments/proto/archive/loops/gcd-source-bound/selected-cases.csv too large for a key-data record
- proto-gcd-source-bound-20261011/attempt-2/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-gcd-source-bound-20261011/attempt-2/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-gcd-source-bound-20261011/attempt-2/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-gcd-source-bound-20261011/attempt-2/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-gcd-source-bound-20261011.tar.gz.001.csv](proto-gcd-source-bound-20261011.tar.gz.001.csv).
