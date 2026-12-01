# proto-deadline-next-20261013-02

Recorded 2026-10-10 from `results/proto-deadline-next-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/deadline-next-verified-steps/README.md](../../../experiments/proto/archive/loops/deadline-next-verified-steps/README.md):

> Analysis, measurements, cuts,
> coverage, attempts. Raw KVM output is compressed
> under `results/proto-deadline-next-20261013-02/`; failed preparation remains
> under `-01/` and the selected source/layout record under `-preflight/`.

Recorded command/input/tool observations:

- `proto-deadline-next-20261013-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-deadline-next-20261013-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-deadline-next-20261013-02/ir-16.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-deadline-next-20261013-02/published-README.md.gz`: the original WK function is still rejected. The test image is Linux
- `proto-deadline-next-20261013-02/published-README.md.gz`: under `results/proto-deadline-next-20261013-02/`; failed preparation remains
- `proto-deadline-next-20261013-02/published-README.md.gz`: `rb_next`. Reuse the parser's [C++ backedge cut](../integer-parser-verified-steps/shape.cpp)
- `proto-deadline-next-20261013-02/published-README.md.gz`: **Result.** Unsplit rejects at instruction 45 after 53 processed instructions.
- `proto-deadline-next-20261013-02/published-README.md.gz`: | Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
- `proto-deadline-next-20261013-02/native/kernel.log.gz`: [    1.414839] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-deadline-next-20261013-02/native/kernel.log.gz`: [    1.430279] busybox (71) used greatest stack depth: 13808 bytes left
- `proto-deadline-next-20261013-02/native/kernel.log.gz`: [    1.450240] control (73) used greatest stack depth: 13680 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 98 regular files and read 65 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-deadline-next-20261013-02/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-next-20261013-02/published-reproduction.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-next-20261013-02/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-next-20261013-02/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-next-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-next-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-deadline-next-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-deadline-next-20261013-02.001.csv](proto-deadline-next-20261013-02.001.csv).
