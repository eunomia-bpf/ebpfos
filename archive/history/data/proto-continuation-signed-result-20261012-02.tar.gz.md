# proto-continuation-signed-result-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-signed-result-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-signed-result/README.md](../../../experiments/proto/archive/loops/continuation-signed-result/README.md):

> Analysis, measurements, execution,
> native controls, correct one,
> correct sixteen, negative one,
> negative sixteen, selected values,
> layout, code comparison,
> interfaces, BTF fields, attempts,
> initial reference failures.
> Compressed raw: `results/proto-continuation-signed-result-20261012-01/`
> (failed fixture reference; native guest only) and `results/proto-continuation-signed-result-20261012-02/`
> (corrected reference and measured BPF comparisons).

Recorded command/input/tool observations:

- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: !51 = distinct !DICompileUnit(language: DW_LANG_C11, file: !52, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !53, retainedTypes: !194, globals: !3967, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: !3973 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3974, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3975, retainedTypes: !4240, globals: !7631, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: br i1 %59, label %call.return, label %child.failed, !dbg !406547
- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: {"argv": ["llvm-dis-18", "/workspaces/repository/results/proto-continuation-signed-result-20261012-02/work/201.bc", "-o", "-"], "rc": 0}
- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-continuation-signed-result-20261012-02/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-signed-result-20261012-02/analysis.md.gz`: and invalid parent re-entry checks pass. Status is returned through the
- `proto-continuation-signed-result-20261012-02/analysis.md.gz`: 32-bit test-run field; the source result is read separately as a full 64-bit
- `proto-continuation-signed-result-20261012-02/analysis.md.gz`: words contain the expected low 32-bit callee result. Negative forms nevertheless

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 107 regular files and read 64 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-signed-result-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-signed-result-20261012-02.tar.gz.001.csv](proto-continuation-signed-result-20261012-02.tar.gz.001.csv).
