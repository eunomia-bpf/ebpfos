# proto-ftrace-trampoline-next-20261013-01

Recorded 2026-10-10 from `results/proto-ftrace-trampoline-next-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/ftrace-trampoline-next-verified-steps/README.md](../../../experiments/proto/archive/loops/ftrace-trampoline-next-verified-steps/README.md):

> Analysis, measurements, coverage,
> comparisons, attempts. Compressed raw:
> `results/proto-ftrace-trampoline-next-20261013-01/` and the prior scoped inspection
> `results/proto-ftrace-trampoline-next-inspect-20261013/`.

Recorded command/input/tool observations:

- `proto-ftrace-trampoline-next-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-ftrace-trampoline-next-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-ftrace-trampoline-next-20261013-01/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-ftrace-trampoline-next-20261013-01/status-addition.txt.gz`: [Entry iterator with serial hashes/CSV](../../../experiments/proto/archive/loops/ftrace-trampoline-next-verified-steps/README.md): ftrace_find_tramp_ops_next preserves advancement past current op, trampoline gating and positive/exclusion searches. Three cuts distinguish already advanced outer ops from mismatching inner entries; all nineteen saved cells and resume edges recorded for U. Step/group admit at 411/474; 3,678 separate-native KVM comparisons preserve 579,226 ordered reads and exact returned entries, zero errors. WK 140427Z records 841 overlapping BusyBox paths; original gain zero. Limits/encoding unchanged, no new KOperation.
- `proto-ftrace-trampoline-next-20261013-01/published-README.md.gz`: | 1 | `ftrace_find_tramp_ops_next.bb.2` → `ftrace_find_tramp_ops_next.bb.1` | Next entry `%24`, already loaded from the rejected/skipped entry's `next` and checked against NULL/end marker; assign PHI `%16`. Preserve sampled query `%8`. | Read the saved next entry's trampoline. Do not re-read the preceding entry's link or sample the query again. |
- `proto-ftrace-trampoline-next-20261013-01/published-README.md.gz`: inlines its original body. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
- `proto-ftrace-trampoline-next-20261013-01/published-README.md.gz`: **Result.** Unsplit rejects its loop at instruction 48 after 62 processed
- `proto-ftrace-trampoline-next-20261013-01/native/kernel.log.gz`: [    1.882197] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-ftrace-trampoline-next-20261013-01/native/kernel.log.gz`: [    1.911047] busybox (72) used greatest stack depth: 13808 bytes left
- `proto-ftrace-trampoline-next-20261013-01/native/kernel.log.gz`: [    2.192816] control (73) used greatest stack depth: 13592 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 104 regular files and read 65 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-ftrace-trampoline-next-20261013-01/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-trampoline-next-20261013-01/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-trampoline-next-20261013-01/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-trampoline-next-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-trampoline-next-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-trampoline-next-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-ftrace-trampoline-next-20261013-01.001.csv](proto-ftrace-trampoline-next-20261013-01.001.csv).
