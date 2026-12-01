# proto-saved-command-next-20261013-01

Recorded 2026-10-10 from `results/proto-saved-command-next-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/saved-command-next-verified-steps/README.md](../../../experiments/proto/archive/loops/saved-command-next-verified-steps/README.md):

> Analysis, measurements, coverage,
> comparisons, attempts. Compressed raw:
> `results/proto-saved-command-next-20261013-01/` and the preceding host-only scoped
> inspection `results/proto-saved-command-next-inspect-20261013/`.

Recorded command/input/tool observations:

- `proto-saved-command-next-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-saved-command-next-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-saved-command-next-20261013-01/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-saved-command-next-20261013-01/published-analysis.md.gz`: rejected at instruction 48 in its context. The private unsplit form rejects
- `proto-saved-command-next-20261013-01/selection.json.gz`: per_function.own_body_verdict=rejected
- `proto-saved-command-next-20261013-01/status-addition.txt.gz`: [Saved-command table iterator/CSV](../../../experiments/proto/archive/loops/saved-command-next-verified-steps/README.md): saved_cmdlines_next cuts after the empty-slot advance and sampled-end check; initial skip, single position increment and global/header sampling stay before re-entry. Step/group admit at 367/430; 4,894 separate-native KVM comparisons preserve 398,374 ordered reads and exactly 4,894 position writes, zero errors. Wrap-to-zero retains the original skip; exact edge and eleven saved cells recorded for U. WK 140427Z records 841 overlapping BusyBox paths, original gain zero. Limits/encoding unchanged, no new KOperation.
- `proto-saved-command-next-20261013-01/published-README.md.gz`: parser's [C++ cut](../integer-parser-verified-steps/shape.cpp) unchanged.
- `proto-saved-command-next-20261013-01/published-README.md.gz`: **Result.** Unsplit rejects its loop at instruction 59 after 358 processed
- `proto-saved-command-next-20261013-01/native/kernel.log.gz`: [    0.626416] busybox (72) used greatest stack depth: 13848 bytes left
- `proto-saved-command-next-20261013-01/native/kernel.log.gz`: [    0.631796] busybox (75) used greatest stack depth: 13704 bytes left
- `proto-saved-command-next-20261013-01/native/kernel.log.gz`: [    0.736492] control (77) used greatest stack depth: 13592 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 104 regular files and read 65 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-saved-command-next-20261013-01/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-saved-command-next-20261013-01/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-saved-command-next-20261013-01/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-saved-command-next-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-saved-command-next-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-saved-command-next-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-saved-command-next-20261013-01.001.csv](proto-saved-command-next-20261013-01.001.csv).
