# proto-strnchr-20261013-01

Recorded 2026-10-10 from `results/proto-strnchr-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/strnchr-verified-steps/README.md](../../../experiments/proto/archive/loops/strnchr-verified-steps/README.md):

> Analysis, measurements, coverage,
> comparisons. Compressed raw: `results/proto-strnchr-20261013-01/`.
> The existing #63 dirty diagnostic image has SHA256
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> Its verifier/JIT and 1,000,000-instruction limit are unchanged; WK uses a
> separate L1 context. Private checked readers leave live buffer authority and
> compiled re-entry open. No original admission gain, product change, native-set
> entry, new KOperation or full batch.

Recorded command/input/tool observations:

- `proto-strnchr-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-strnchr-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-strnchr-20261013-01/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-strnchr-20261013-01/published-README.md.gz`: its match-before-NUL order, full-width count and NULL failure result?
- `proto-strnchr-20261013-01/published-analysis.md.gz`: WK `084455Z` records a compiled but rejected original, with a jump-limit cause
- `proto-strnchr-20261013-01/published-README.md.gz`: [C++ loop cut](../integer-parser-verified-steps/shape.cpp) unchanged. Separate
- `proto-strnchr-20261013-01/published-README.md.gz`: **Result.** Uncut rejects at 8,193 jumps after 61,461 processed instructions.
- `proto-strnchr-20261013-01/native/kernel.log.gz`: [    1.996740] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-strnchr-20261013-01/native/kernel.log.gz`: [    2.011199] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-strnchr-20261013-01/native/kernel.log.gz`: [    2.051288] control (75) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 93 regular files and read 63 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-strnchr-20261013-01/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strnchr-20261013-01/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strnchr-20261013-01/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strnchr-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strnchr-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strnchr-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-strnchr-20261013-01.001.csv](proto-strnchr-20261013-01.001.csv).
