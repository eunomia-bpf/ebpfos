# proto-constant-lookup-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-constant-lookup-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/constant-lookup-verified-steps/analysis.md](../../../experiments/proto/archive/loops/constant-lookup-verified-steps/analysis.md):

> `results/proto-constant-lookup-20261012-01/` retains a `-Wsign-compare`
> controller build failure in its fixture offset assertion. No guest ran.
> Casting the known nonnegative selected offset to its address width repairs the
> assertion; neither Linux nor the generic cut changes. The unused borrowed
> parser main's existing non-void-return warning remains retained and uninvoked.

Recorded command/input/tool observations:

- `proto-constant-lookup-20261012-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-constant-lookup-20261012-01/ir-16.log.gz`: !37 = distinct !DICompileUnit(language: DW_LANG_C11, file: !38, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !39, retainedTypes: !180, globals: !3959, splitDebugInlining: false, nameTableKind: None)
- `proto-constant-lookup-20261012-01/ir-16.log.gz`: !3965 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3966, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3967, retainedTypes: !4232, globals: !7623, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-constant-lookup-20261012-01/control-build.log.gz`: /workspaces/repository/results/proto-constant-lookup-20261012-01/work/sources/constant-lookup-verified-steps/control.cpp:102:65: error: comparison of integers of different signs: 'U64' (aka 'unsigned long long') and 'int' [-Werror,-Wsign-compare]
- `proto-constant-lookup-20261012-01/ir-16.log.gz`: !3240 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3233, file: !53, line: 100, baseType: !3241, size: 64, offset: 128)
- `proto-constant-lookup-20261012-01/control-build.log.gz`: {"argv": ["clang++-18", "-O2", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-static", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/results/proto-constant-lookup-20261012-01/work/sources/constant-lookup-verified-steps/control.cpp", "/workspaces/repository/results/proto-constant-lookup-20261012-01/work/native.o", "/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd", "-o", "/workspaces/repository/results/proto-constant-lookup-20261012-01/work/control"], "rc": 1}
- `proto-constant-lookup-20261012-01/control-build.log.gz`: 102 |     }else if(event[1]==8)inputErrors+=ref.selected<0 || event[0]!=TABLE_OFFSET+ref.selected*ROW_BYTES+8 || event[2]!=ref.result;
- `proto-constant-lookup-20261012-01/failure.log.gz`: RuntimeError: control-build: /workspaces/repository/results/proto-constant-lookup-20261012-01/work/sources/constant-lookup-verified-steps/control.cpp:102:65: error: comparison of integers of different signs: 'U64' (aka 'unsigned long long') and 'int' [-Werror,-Wsign-compare]
- `proto-constant-lookup-20261012-01/failure.log.gz`: 102 |     }else if(event[1]==8)inputErrors+=ref.selected<0 || event[0]!=TABLE_OFFSET+ref.selected*ROW_BYTES+8 || event[2]!=ref.result;
- `proto-constant-lookup-20261012-01/failure.log.gz`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 42 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-constant-lookup-20261012-01.tar.gz.001.csv](proto-constant-lookup-20261012-01.tar.gz.001.csv).
