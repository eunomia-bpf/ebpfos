# proto-continuation-compiled-copy-20261012-01

Recorded 2026-10-10 from `results/proto-continuation-compiled-copy-20261012-01`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-compiled-copy/README.md](../../../experiments/proto/archive/loops/continuation-compiled-copy/README.md):

> Analysis, compiler measurements,
> execution counts, native-copy comparisons,
> BPF-copy comparisons, Linux controls,
> actual BTF fields, map allocations and
> attempts.
> Compressed raw: `results/proto-continuation-compiled-copy-20261012-01/`
> and `results/proto-continuation-compiled-copy-20261012-02/`.

Recorded command/input/tool observations:

- `proto-continuation-compiled-copy-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-continuation-compiled-copy-20261012-01/ir-616.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-compiled-copy-20261012-01/ir-616.log.gz`: !79 = distinct !DICompileUnit(language: DW_LANG_C11, file: !80, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !81, retainedTypes: !222, globals: !3988, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-compiled-copy-20261012-01/ir-616.log.gz`: !3272 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3265, file: !95, line: 100, baseType: !3273, size: 64, offset: 128)
- `proto-continuation-compiled-copy-20261012-01/ir-616.log.gz`: !4151 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-continuation-compiled-copy-20261012-01/ir-616.log.gz`: switch i64 %9, label %invalid.phase [
- `proto-continuation-compiled-copy-20261012-01/ir-616.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-continuation-compiled-copy-20261012-01/ir-616.log.gz`: !1004 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !1001, file: !905, line: 625, baseType: !223, size: 64, offset: 128)
- `proto-continuation-compiled-copy-20261012-01/native/kernel.log.gz`: [    1.367401] busybox (68) used greatest stack depth: 13848 bytes left
- `proto-continuation-compiled-copy-20261012-01/native/kernel.log.gz`: [    1.379490] busybox (71) used greatest stack depth: 13840 bytes left
- `proto-continuation-compiled-copy-20261012-01/native/kernel.log.gz`: [    1.401551] control (73) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 74 regular files and read 41 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-compiled-copy-20261012-01.001.csv](proto-continuation-compiled-copy-20261012-01.001.csv).
