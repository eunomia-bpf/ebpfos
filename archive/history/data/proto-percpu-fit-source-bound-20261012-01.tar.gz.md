# proto-percpu-fit-source-bound-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-fit-source-bound-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/percpu-fit-source-bound/README.md](../../../experiments/proto/archive/loops/percpu-fit-source-bound/README.md):

> Analysis, measurements, coverage,
> comparisons, native controls, attempts.
> Compressed raw: `results/proto-percpu-fit-source-bound-20261012-01/` and
> `-02/`. Run one executes both guests with compact verifier statistics. Run
> two loads only the exact seven admitted objects with full logs; it executes
> no source entry. Named scan/group successes, work/states, loaded sizes and
> image match. No verifier limit or program is changed for logging.

Recorded command/input/tool observations:

- `proto-percpu-fit-source-bound-20261012-01/ir-1512.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-fit-source-bound-20261012-01/ir-1512.log.gz`: !35 = distinct !DICompileUnit(language: DW_LANG_C11, file: !36, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-fit-source-bound-20261012-01/ir-1512.log.gz`: !41 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-percpu-fit-source-bound-20261012-01/ir-1512.log.gz`: !391 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !392}
- `proto-percpu-fit-source-bound-20261012-01/ir-1512.log.gz`: !1192 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1193}
- `proto-percpu-fit-source-bound-20261012-01/measurements.csv.gz`: numeric.calls.count=8
- `proto-percpu-fit-source-bound-20261012-01/ir-1512.log.gz`: br i1 %0, label %invalid.record, label %dispatch, !dbg !7898
- `proto-percpu-fit-source-bound-20261012-01/ir-1512.log.gz`: invalid.record:                                   ; preds = %dispatch, %record.guard
- `proto-percpu-fit-source-bound-20261012-01/analysis.md.gz`: fail. There are 138 unaligned interior starts, 291 windows wider than the
- `proto-percpu-fit-source-bound-20261012-01/analysis.md.gz`: request, and 95 failed searches retaining nonzero size. Trace replay checks
- `proto-percpu-fit-source-bound-20261012-01/analysis.md.gz`: An early extraction read preceded run two's completed output and failed on

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 119 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-percpu-fit-source-bound-20261012-01/attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-fit-source-bound-20261012-01/coverage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-percpu-fit-source-bound-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-percpu-fit-source-bound-20261012-01.tar.gz.001.csv](proto-percpu-fit-source-bound-20261012-01.tar.gz.001.csv).
