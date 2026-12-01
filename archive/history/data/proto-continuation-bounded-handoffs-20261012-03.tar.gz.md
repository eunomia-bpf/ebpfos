# proto-continuation-bounded-handoffs-20261012-03.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-bounded-handoffs-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-bounded-handoffs/README.md](../../../experiments/proto/archive/loops/continuation-bounded-handoffs/README.md):

> ```sh
> python3 experiments/proto/archive/loops/continuation-bounded-handoffs/run.py --out results/<fresh-run>
> python3 experiments/proto/archive/loops/continuation-bounded-handoffs/extract.py \
>   --raw results/proto-continuation-bounded-handoffs-20261012-03 \
>   --failed-raw results/proto-continuation-bounded-handoffs-20261012-01 \
>   --build-failure results/proto-continuation-bounded-handoffs-20261012-02
> ```

Recorded command/input/tool observations:

- `proto-continuation-bounded-handoffs-20261012-03/ir-602.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-bounded-handoffs-20261012-03/ir-602.log.gz`: !79 = distinct !DICompileUnit(language: DW_LANG_C11, file: !80, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !81, retainedTypes: !222, globals: !3988, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-bounded-handoffs-20261012-03/ir-602.log.gz`: !3994 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3995, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3996, retainedTypes: !4261, globals: !7652, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-bounded-handoffs-20261012-03/ir-602.log.gz`: br i1 %22, label %handoff.failed, label %handoff.ready, !dbg !406516
- `proto-continuation-bounded-handoffs-20261012-03/ir-602.log.gz`: handoff.failed:                                   ; preds = %handoff.ready, %destination
- `proto-continuation-bounded-handoffs-20261012-03/ir-602.log.gz`: switch i64 %9, label %invalid.phase [
- `proto-continuation-bounded-handoffs-20261012-03/ir-602.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-bounded-handoffs-20261012-03/ir-601.log.gz`: !402851 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !398464, file: !95, line: 100, baseType: !402852, size: 64, offset: 128)
- `proto-continuation-bounded-handoffs-20261012-03/ir-601.log.gz`: !404619 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !404616, file: !905, line: 625, baseType: !223, size: 64, offset: 128)
- `proto-continuation-bounded-handoffs-20261012-03/ir-601.log.gz`: !406409 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 105 regular files and read 63 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-bounded-handoffs-20261012-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-bounded-handoffs-20261012-03.tar.gz.001.csv](proto-continuation-bounded-handoffs-20261012-03.tar.gz.001.csv), [proto-continuation-bounded-handoffs-20261012-03.tar.gz.002.csv](proto-continuation-bounded-handoffs-20261012-03.tar.gz.002.csv), [proto-continuation-bounded-handoffs-20261012-03.tar.gz.003.csv](proto-continuation-bounded-handoffs-20261012-03.tar.gz.003.csv), [proto-continuation-bounded-handoffs-20261012-03.tar.gz.004.csv](proto-continuation-bounded-handoffs-20261012-03.tar.gz.004.csv).
