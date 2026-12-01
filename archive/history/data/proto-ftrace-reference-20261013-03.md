# proto-ftrace-reference-20261013-03

Recorded 2026-10-10 from `results/proto-ftrace-reference-20261013-03`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/ftrace-reference-verified-steps/README.md](../../../experiments/proto/archive/loops/ftrace-reference-verified-steps/README.md):

> Analysis, measurements, coverage,
> comparisons, attempts. Successful compressed raw:
> `results/proto-ftrace-reference-20261013-03/`. Earlier host-only attempts retain
> a shadowed C++ function name (`-01/`) and omitted original callee (`-02/`).

Recorded command/input/tool observations:

- `proto-ftrace-reference-20261013-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-ftrace-reference-20261013-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-ftrace-reference-20261013-03/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-ftrace-reference-20261013-03/published-README.md.gz`: Each mismatch takes one cut, including the last mismatching entry in a failed
- `proto-ftrace-reference-20261013-03/published-analysis.md.gz`: The README names both exact mismatch edges, cursor PHIs and saved cells.
- `proto-ftrace-reference-20261013-03/published-README.md.gz`: paths**. The [earlier lookup](../ftrace-lookup-verified-steps/README.md) measured
- `proto-ftrace-reference-20261013-03/published-README.md.gz`: split form inlines its actual body. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
- `proto-ftrace-reference-20261013-03/published-README.md.gz`: **Result.** Unsplit rejects its loop at instruction 166 after 188 processed
- `proto-ftrace-reference-20261013-03/native/kernel.log.gz`: [    1.728124] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-ftrace-reference-20261013-03/native/kernel.log.gz`: [    1.732203] busybox (69) used greatest stack depth: 13840 bytes left
- `proto-ftrace-reference-20261013-03/native/kernel.log.gz`: [    1.841967] control (73) used greatest stack depth: 13592 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 105 regular files and read 66 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-ftrace-reference-20261013-03/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-reference-20261013-03/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-reference-20261013-03/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-reference-20261013-03/publication.log.gz: text exceeded the reader limit; its size is recorded in the CSV
- proto-ftrace-reference-20261013-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-reference-20261013-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-reference-20261013-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-ftrace-reference-20261013-03.001.csv](proto-ftrace-reference-20261013-03.001.csv).
