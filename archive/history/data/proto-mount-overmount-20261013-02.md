# proto-mount-overmount-20261013-02

Recorded 2026-10-10 from `results/proto-mount-overmount-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/mount-overmount-verified-steps/README.md](../../../experiments/proto/archive/loops/mount-overmount-verified-steps/README.md):

> Analysis, measurements, coverage,
> comparisons, attempts. Compressed successful raw:
> `results/proto-mount-overmount-20261013-02/`; the first controller build under
> `-01/` failed before either guest ran.

Recorded command/input/tool observations:

- `proto-mount-overmount-20261013-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-mount-overmount-20261013-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-mount-overmount-20261013-02/ir-16.log.gz`: !36 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-mount-overmount-20261013-02/published-README.md.gz`: `bb.1` reads `to->mnt.mnt_root` and `mp->m_dentry`; mismatch returns false.
- `proto-mount-overmount-20261013-02/published-README.md.gz`: `-01/` failed before either guest ran.
- `proto-mount-overmount-20261013-02/published-README.md.gz`: inlined `peers` comparison. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
- `proto-mount-overmount-20261013-02/published-README.md.gz`: and observed calls match an independent result model. Native ordered histories
- `proto-mount-overmount-20261013-02/published-README.md.gz`: **Result.** Unsplit rejects its loop at instruction 45 after 117 processed
- `proto-mount-overmount-20261013-02/native/kernel.log.gz`: [    1.788936] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-mount-overmount-20261013-02/native/kernel.log.gz`: [    1.806887] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-mount-overmount-20261013-02/native/kernel.log.gz`: [    1.822285] busybox (71) used greatest stack depth: 13800 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 104 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-mount-overmount-20261013-02/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-mount-overmount-20261013-02/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-mount-overmount-20261013-02/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-mount-overmount-20261013-02/publication.log.gz: text exceeded the reader limit; its size is recorded in the CSV
- proto-mount-overmount-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-mount-overmount-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-mount-overmount-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-mount-overmount-20261013-02.001.csv](proto-mount-overmount-20261013-02.001.csv).
