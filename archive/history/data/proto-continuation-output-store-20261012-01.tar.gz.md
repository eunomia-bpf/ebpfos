# proto-continuation-output-store-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-output-store-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-output-store/README.md](../../../experiments/proto/archive/loops/continuation-output-store/README.md):

> Analysis, measurements, execution,
> native controls, store history, layout,
> interfaces, BTF fields, code comparison,
> attempts, correct one,
> correct sixteen, negative one,
> negative sixteen, correct re-entry,
> grouped re-entry, negative re-entry,
> grouped negative re-entry.
> Compressed raw: `results/proto-continuation-output-store-20261012-01/`
> (execution passes; report rejects duplicate BTF group names) and
> `results/proto-continuation-output-store-20261012-02/`
> (names repaired; matching execution; report argument-shadow error retained).

Recorded command/input/tool observations:

- `proto-continuation-output-store-20261012-01/ir-201.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-output-store-20261012-01/ir-201.log.gz`: !60 = distinct !DICompileUnit(language: DW_LANG_C11, file: !61, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !62, retainedTypes: !203, globals: !3976, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-output-store-20261012-01/ir-201.log.gz`: !3982 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3983, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3984, retainedTypes: !4249, globals: !7640, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-output-store-20261012-01/ir-201.log.gz`: br i1 %76, label %call.return, label %child.failed, !dbg !406608
- `proto-continuation-output-store-20261012-01/ir-201.log.gz`: child.failed:                                     ; preds = %child.check
- `proto-continuation-output-store-20261012-01/ir-201.log.gz`: switch i64 %4, label %invalid.phase [
- `proto-continuation-output-store-20261012-01/ir-201.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-output-store-20261012-01/native/kernel.log.gz`: [    1.318566] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-continuation-output-store-20261012-01/native/kernel.log.gz`: [    1.330522] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-continuation-output-store-20261012-01/native/kernel.log.gz`: [    1.345182] busybox (72) used greatest stack depth: 13840 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 94 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-output-store-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-output-store-20261012-01.tar.gz.001.csv](proto-continuation-output-store-20261012-01.tar.gz.001.csv), [proto-continuation-output-store-20261012-01.tar.gz.002.csv](proto-continuation-output-store-20261012-01.tar.gz.002.csv), [proto-continuation-output-store-20261012-01.tar.gz.003.csv](proto-continuation-output-store-20261012-01.tar.gz.003.csv), [proto-continuation-output-store-20261012-01.tar.gz.004.csv](proto-continuation-output-store-20261012-01.tar.gz.004.csv), [proto-continuation-output-store-20261012-01.tar.gz.005.csv](proto-continuation-output-store-20261012-01.tar.gz.005.csv), [proto-continuation-output-store-20261012-01.tar.gz.006.csv](proto-continuation-output-store-20261012-01.tar.gz.006.csv).
