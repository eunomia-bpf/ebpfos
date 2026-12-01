# proto-ftrace-hash-equal-20261013-01

Recorded 2026-10-10 from `results/proto-ftrace-hash-equal-20261013-01`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/ftrace-hash-equal-verified-steps/README.md](../../../experiments/proto/archive/loops/ftrace-hash-equal-verified-steps/README.md):

> Analysis, measurements, coverage,
> comparisons, native histories. Compressed raw:
> `results/proto-ftrace-hash-equal-20261013-01/`. The existing #63 dirty diagnostic
> image has SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
> its verifier/JIT and budgets are unchanged, and its context differs from WK's
> L1 image. These are checked private source-access adapters, leaving live object
> lifetime, locking, typed authority and compiled re-entry open. No original WK
> admission gain, product change, native-set entry, new KOperation or full batch.

Recorded command/input/tool observations:

- `proto-ftrace-hash-equal-20261013-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-ftrace-hash-equal-20261013-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-ftrace-hash-equal-20261013-01/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-ftrace-hash-equal-20261013-01/deadline-shape-readback.md.gz`: the original WK function is still rejected. The test image is Linux
- `proto-ftrace-hash-equal-20261013-01/deadline-shape-readback.md.gz`: under `results/proto-deadline-next-20261013-02/`; failed preparation remains
- `proto-ftrace-hash-equal-20261013-01/published-README.md.gz`: inlined lookup. Reuse the parser's [C++ backedge cut](../integer-parser-verified-steps/shape.cpp)
- `proto-ftrace-hash-equal-20261013-01/published-README.md.gz`: **Result.** Uncut rejects at 8,193 jumps after 95,637 processed instructions.
- `proto-ftrace-hash-equal-20261013-01/published-README.md.gz`: unchanged. All **806 compiled comparisons** preserve the Boolean result,
- `proto-ftrace-hash-equal-20261013-01/native/kernel.log.gz`: [    1.387087] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-ftrace-hash-equal-20261013-01/native/kernel.log.gz`: [    1.402676] busybox (72) used greatest stack depth: 13808 bytes left
- `proto-ftrace-hash-equal-20261013-01/native/kernel.log.gz`: [    1.422579] control (73) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 99 regular files and read 66 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-ftrace-hash-equal-20261013-01/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-hash-equal-20261013-01/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-hash-equal-20261013-01/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-hash-equal-20261013-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-hash-equal-20261013-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-ftrace-hash-equal-20261013-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-ftrace-hash-equal-20261013-01.001.csv](proto-ftrace-hash-equal-20261013-01.001.csv).
