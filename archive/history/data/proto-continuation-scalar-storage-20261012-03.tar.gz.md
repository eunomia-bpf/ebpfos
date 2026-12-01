# proto-continuation-scalar-storage-20261012-03.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-scalar-storage-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/continuation-scalar-storage/analysis.md](../../../experiments/proto/continuation-scalar-storage/analysis.md):

> All three raw directories are cited here:
> `results/proto-continuation-scalar-storage-20261012-01/`,
> `results/proto-continuation-scalar-storage-20261012-02/`, and
> `results/proto-continuation-scalar-storage-20261012-03/`.
> They retain compressed sources, commands, LLVM/ELF, native and compiled guest
> logs and source-event streams. Each adjacent CSV is under 1 MB. Private build
> files are compressed, read back and removed only after publication is pushed.

Recorded command/input/tool observations:

- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: !15 = distinct !DICompileUnit(language: DW_LANG_C11, file: !16, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !17, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: !77 = distinct !DICompileUnit(language: DW_LANG_C11, file: !78, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !79, retainedTypes: !220, globals: !3990, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: br i1 %110, label %pending43, label %child.failed, !dbg !406684, !prototype.child.complete !406686
- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: switch i64 %4, label %invalid.phase [
- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-scalar-storage-20261012-03/ir-201.log.gz`: switch i64 %14, label %invalid.phase [
- `proto-continuation-scalar-storage-20261012-03/native/kernel.log.gz`: [    7.631814] busybox (74) used greatest stack depth: 13840 bytes left
- `proto-continuation-scalar-storage-20261012-03/publication-status.log.gz`: M tools/componentizer/plan/x86_ir_pass.cpp
- `proto-continuation-scalar-storage-20261012-03/publication-status.log.gz`: M tools/componentizer/static_calls/pass.cpp

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 101 regular files and read 59 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-scalar-storage-20261012-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-scalar-storage-20261012-03.tar.gz.001.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.001.csv), [proto-continuation-scalar-storage-20261012-03.tar.gz.002.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.002.csv), [proto-continuation-scalar-storage-20261012-03.tar.gz.003.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.003.csv), [proto-continuation-scalar-storage-20261012-03.tar.gz.004.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.004.csv), [proto-continuation-scalar-storage-20261012-03.tar.gz.005.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.005.csv), [proto-continuation-scalar-storage-20261012-03.tar.gz.006.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.006.csv), [proto-continuation-scalar-storage-20261012-03.tar.gz.007.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.007.csv), [proto-continuation-scalar-storage-20261012-03.tar.gz.008.csv](proto-continuation-scalar-storage-20261012-03.tar.gz.008.csv).
