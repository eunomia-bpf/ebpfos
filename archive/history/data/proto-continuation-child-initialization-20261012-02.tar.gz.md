# proto-continuation-child-initialization-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-child-initialization-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-child-initialization/analysis.md](../../../experiments/proto/archive/loops/continuation-child-initialization/analysis.md):

> Attempt 01 emitted all four forms but stopped at the controller's misleading
> nested-loop indentation before any guest ran. It also retains the inherited
> unused helper-main return warning. Explicit braces and an explicit return
> repair those host diagnostics. Attempt 02 builds cleanly, executes separate
> native and BPF KVM guests, and passes extraction. Both attempts' compressed
> sources, commands and raw output are retained under
> `results/proto-continuation-child-initialization-20261012-01/` and
> `results/proto-continuation-child-initialization-20261012-02/`. Attempt 02 also
> contains full entry/event streams, emitted LLVM/ELF and verifier logs. Adjacent
> CSVs retain key counts, field summaries and failures; each is below 1 MB.
> Expanded private build files are archived and read back before removal after
> this analysis and the extracts are pushed.

Recorded command/input/tool observations:

- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: !15 = distinct !DICompileUnit(language: DW_LANG_C11, file: !16, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !17, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: !77 = distinct !DICompileUnit(language: DW_LANG_C11, file: !78, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !79, retainedTypes: !220, globals: !3990, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: br i1 %110, label %pending43, label %child.failed, !dbg !406651, !prototype.child.complete !406653
- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: switch i64 %7, label %invalid.phase [
- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-child-initialization-20261012-02/ir-201.log.gz`: switch i64 %14, label %invalid.phase [
- `proto-continuation-child-initialization-20261012-02/publication-status.log.gz`: ?? docs/history/data/proto-continuation-signed-result-20261012-01.tar.gz.md
- `proto-continuation-child-initialization-20261012-02/publication-status.log.gz`: ?? docs/history/data/proto-continuation-signed-result-20261012-02.tar.gz.001.csv
- `proto-continuation-child-initialization-20261012-02/publication-status.log.gz`: ?? docs/history/data/proto-continuation-signed-result-20261012-02.tar.gz.md

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 101 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-child-initialization-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-child-initialization-20261012-02.tar.gz.001.csv](proto-continuation-child-initialization-20261012-02.tar.gz.001.csv), [proto-continuation-child-initialization-20261012-02.tar.gz.002.csv](proto-continuation-child-initialization-20261012-02.tar.gz.002.csv), [proto-continuation-child-initialization-20261012-02.tar.gz.003.csv](proto-continuation-child-initialization-20261012-02.tar.gz.003.csv), [proto-continuation-child-initialization-20261012-02.tar.gz.004.csv](proto-continuation-child-initialization-20261012-02.tar.gz.004.csv), [proto-continuation-child-initialization-20261012-02.tar.gz.005.csv](proto-continuation-child-initialization-20261012-02.tar.gz.005.csv), [proto-continuation-child-initialization-20261012-02.tar.gz.006.csv](proto-continuation-child-initialization-20261012-02.tar.gz.006.csv), [proto-continuation-child-initialization-20261012-02.tar.gz.007.csv](proto-continuation-child-initialization-20261012-02.tar.gz.007.csv), [proto-continuation-child-initialization-20261012-02.tar.gz.008.csv](proto-continuation-child-initialization-20261012-02.tar.gz.008.csv).
