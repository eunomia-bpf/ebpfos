# proto-percpu-region-source-bound-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-region-source-bound-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/percpu-region-source-bound/README.md](../../../experiments/proto/archive/loops/percpu-region-source-bound/README.md):

> Analysis, measurements, coverage,
> comparisons, native controls, attempts.
> Compressed raw: `results/proto-percpu-region-source-bound-20261012-01/`
> through `-04/`. The first controller fails a host indentation warning before
> guests. Run two completes execution with compact verifier statistics. Run
> three's basic logs retain only the final observer success; run four's full
> logs retain the scan's named success. Both retries load identical objects on
> the same image and execute no source entry.

Recorded command/input/tool observations:

- `proto-percpu-region-source-bound-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-percpu-region-source-bound-20261012-01/ir-0.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-percpu-region-source-bound-20261012-01/ir-0.log.gz`: !35 = distinct !DICompileUnit(language: DW_LANG_C11, file: !36, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-percpu-region-source-bound-20261012-01/control-build.log.gz`: /workspaces/repository/results/proto-percpu-region-source-bound-20261012-01/work/sources/percpu-region-source-bound/control.cpp:130:4: error: misleading indentation; statement is not part of the previous 'for' [-Werror,-Wmisleading-indentation]
- `proto-percpu-region-source-bound-20261012-01/ir-0.log.gz`: !391 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !392}
- `proto-percpu-region-source-bound-20261012-01/control-build.log.gz`: 1 error generated.
- `proto-percpu-region-source-bound-20261012-01/ir-0.log.gz`: br i1 %0, label %invalid.record, label %dispatch, !dbg !7898
- `proto-percpu-region-source-bound-20261012-01/ir-100512.log.gz`: !5619 = !{i32 0, i32 4133, !"struct rc.error", !1750}
- `proto-percpu-region-source-bound-20261012-01/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-percpu-region-source-bound-20261012-01/work/sources/percpu-region-source-bound/control.cpp:130:4: error: misleading indentation; statement is not part of the previous 'for' [-Werror,-Wmisleading-indentation]
- `proto-percpu-region-source-bound-20261012-01/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 63 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-percpu-region-source-bound-20261012-01.tar.gz.001.csv](proto-percpu-region-source-bound-20261012-01.tar.gz.001.csv).
