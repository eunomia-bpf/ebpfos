# proto-integer-parser-verified-steps-20261011-03.tar.gz

Recorded 2026-10-10 from `results/proto-integer-parser-verified-steps-20261011-03.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/integer-parser-verified-steps/README.md](../../../experiments/proto/archive/loops/integer-parser-verified-steps/README.md):

> Analysis, measurements, comparisons,
> native oracle, WK priorities.
> Raw: `results/proto-integer-parser-verified-steps-20261011-03/`, compressed;
> attempts `-01` and `-02` are retained separately.

Recorded command/input/tool observations:

- `proto-integer-parser-verified-steps-20261011-03/final-ir-0.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-integer-parser-verified-steps-20261011-03/final-ir-0.log.gz`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-integer-parser-verified-steps-20261011-03/final-ir-1.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-integer-parser-verified-steps-20261011-03/ranked-failures.json.gz`: [0].own_body_verdict=rejected
- `proto-integer-parser-verified-steps-20261011-03/ranked-failures.json.gz`: [0].failed_subprogram=_parse_integer_limit
- `proto-integer-parser-verified-steps-20261011-03/ranked-failures.json.gz`: [1].own_body_verdict=rejected
- `proto-integer-parser-verified-steps-20261011-03/native/kernel.log.gz`: [    1.302343] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-integer-parser-verified-steps-20261011-03/native/kernel.log.gz`: [    1.316810] busybox (68) used greatest stack depth: 13840 bytes left
- `proto-integer-parser-verified-steps-20261011-03/final-native-shape.log.gz`: {"argv": ["/workspaces/repository/results/proto-integer-parser-verified-steps-20261011-03/work/shape", "/workspaces/repository/results/proto-integer-parser-verified-steps-20261011-03/work/source.bc", "native", "0", "/workspaces/repository/results/proto-integer-parser-verified-steps-20261011-03/work/native.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 73 regular files and read 43 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-integer-parser-verified-steps-20261011-03/compiled/layouts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-integer-parser-verified-steps-20261011-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-integer-parser-verified-steps-20261011-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-integer-parser-verified-steps-20261011-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-integer-parser-verified-steps-20261011-03.tar.gz.001.csv](proto-integer-parser-verified-steps-20261011-03.tar.gz.001.csv).
