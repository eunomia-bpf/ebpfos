# proto-continuation-bounded-handoffs-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-bounded-handoffs-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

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

- `proto-continuation-bounded-handoffs-20261012-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-continuation-bounded-handoffs-20261012-02/source-ir.log.gz`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !145, globals: !3928, splitDebugInlining: false, nameTableKind: None)
- `proto-continuation-bounded-handoffs-20261012-02/source-ir.log.gz`: !3934 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3935, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3936, retainedTypes: !4201, globals: !7592, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-bounded-handoffs-20261012-02/source-ir.log.gz`: !3209 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3202, file: !17, line: 100, baseType: !3210, size: 64, offset: 128)
- `proto-continuation-bounded-handoffs-20261012-02/source-ir.log.gz`: !4091 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `proto-continuation-bounded-handoffs-20261012-02/source-ir.log.gz`: !935 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !932, file: !836, line: 625, baseType: !147, size: 64, offset: 128)
- `proto-continuation-bounded-handoffs-20261012-02/failure.log.gz`: /workspaces/repository/results/proto-continuation-bounded-handoffs-20261012-02/work/sources/continuation-bounded-handoffs/shape.cpp:36:2: error: 'auto' deduced as 'DIBasicType' in declaration of 'result' and deduced as 'DIDerivedType' in declaration of 'argument'
- `proto-continuation-bounded-handoffs-20261012-02/failure.log.gz`: 36 |  auto *result=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned),*argument=d.createPointerType(nullptr,64);
- `proto-continuation-bounded-handoffs-20261012-02/failure.log.gz`: 1 warning and 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-continuation-bounded-handoffs-20261012-02.tar.gz.001.csv](proto-continuation-bounded-handoffs-20261012-02.tar.gz.001.csv).
