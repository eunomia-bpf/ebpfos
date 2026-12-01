# proto-continuation-interleaved-local-output-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-interleaved-local-output-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-interleaved-local-output/README.md](../../../experiments/proto/archive/loops/continuation-interleaved-local-output/README.md):

> Analysis, measurements, execution,
> stores, selected entries,
> local loads and attempt. Compressed raw:
> `results/proto-continuation-interleaved-local-output-20261012-01/`.

Recorded command/input/tool observations:

- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: !15 = distinct !DICompileUnit(language: DW_LANG_C11, file: !16, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !17, globals: !25, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: !83 = distinct !DICompileUnit(language: DW_LANG_C11, file: !84, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !85, retainedTypes: !226, globals: !3994, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: br i1 %143, label %pending43, label %child.failed, !dbg !406682
- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: switch i64 %7, label %invalid.phase [
- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-interleaved-local-output-20261012-01/ir-201.log.gz`: switch i64 %47, label %invalid.phase [
- `proto-continuation-interleaved-local-output-20261012-01/native/kernel.log.gz`: [    1.857711] kwatchdog (58) used greatest stack depth: 15048 bytes left
- `proto-continuation-interleaved-local-output-20261012-01/native/kernel.log.gz`: [    2.897098] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-continuation-interleaved-local-output-20261012-01/native/kernel.log.gz`: [    2.912076] busybox (72) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 100 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-interleaved-local-output-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-interleaved-local-output-20261012-01.tar.gz.001.csv](proto-continuation-interleaved-local-output-20261012-01.tar.gz.001.csv), [proto-continuation-interleaved-local-output-20261012-01.tar.gz.002.csv](proto-continuation-interleaved-local-output-20261012-01.tar.gz.002.csv), [proto-continuation-interleaved-local-output-20261012-01.tar.gz.003.csv](proto-continuation-interleaved-local-output-20261012-01.tar.gz.003.csv), [proto-continuation-interleaved-local-output-20261012-01.tar.gz.004.csv](proto-continuation-interleaved-local-output-20261012-01.tar.gz.004.csv), [proto-continuation-interleaved-local-output-20261012-01.tar.gz.005.csv](proto-continuation-interleaved-local-output-20261012-01.tar.gz.005.csv), [proto-continuation-interleaved-local-output-20261012-01.tar.gz.006.csv](proto-continuation-interleaved-local-output-20261012-01.tar.gz.006.csv), [proto-continuation-interleaved-local-output-20261012-01.tar.gz.007.csv](proto-continuation-interleaved-local-output-20261012-01.tar.gz.007.csv).
