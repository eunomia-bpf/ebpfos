# proto-acpi-pm-verified-steps-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-acpi-pm-verified-steps-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/acpi-pm-verified-steps/README.md](../../../experiments/proto/archive/loops/acpi-pm-verified-steps/README.md):

> See analysis, measurements,
> comparisons, native results,
> earlier caller-checked run, port instructions,
> hardware setup and attempts.
> Compressed raw: `results/proto-acpi-pm-verified-steps-20261012-01/`, `-02/`
> and `-03/`. The first controller build fails before any guest runs.

Recorded command/input/tool observations:

- `proto-acpi-pm-verified-steps-20261012-01/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-pm-verified-steps-20261012-01/ir-16.log.gz`: !36 = distinct !DICompileUnit(language: DW_LANG_C11, file: !37, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !38, retainedTypes: !180, globals: !3958, splitDebugInlining: false, nameTableKind: None)
- `proto-acpi-pm-verified-steps-20261012-01/ir-16.log.gz`: !3964 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3965, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3966, retainedTypes: !4231, globals: !7622, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-acpi-pm-verified-steps-20261012-01/control-build.log.gz`: /workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/sources/acpi-pm-verified-steps/cases.h:20:3: error: misleading indentation; statement is not part of the previous 'for' [-Werror,-Wmisleading-indentation]
- `proto-acpi-pm-verified-steps-20261012-01/control-build.log.gz`: /workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/sources/acpi-pm-verified-steps/control.cpp:12:10: error: redefinition of 'pmtmr_ioport'
- `proto-acpi-pm-verified-steps-20261012-01/codegen-1.log.gz`: {"argv": ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-stack-size-section", "-filetype=obj", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/1.bc", "-o", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/1.o"], "rc": 0}
- `proto-acpi-pm-verified-steps-20261012-01/shape-0.log.gz`: {"argv": ["/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/shape", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/combined.bc", "bpf", "0", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/0.bc", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/source-opcodes.o"], "rc": 0}
- `proto-acpi-pm-verified-steps-20261012-01/stack-0.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/0.o"], "rc": 0}
- `proto-acpi-pm-verified-steps-20261012-01/native-shape.log.gz`: {"argv": ["/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/shape", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/source.bc", "native", "0", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/native.bc", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/source-opcodes.o"], "rc": 0}
- `proto-acpi-pm-verified-steps-20261012-01/stack-1.log.gz`: {"argv": ["llvm-readobj-18", "--stack-sizes", "/workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/1.o"], "rc": 0}
- `proto-acpi-pm-verified-steps-20261012-01/stack-1.log.gz`: File: /workspaces/repository/results/proto-acpi-pm-verified-steps-20261012-01/work/1.o

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 50 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-acpi-pm-verified-steps-20261012-01.tar.gz.001.csv](proto-acpi-pm-verified-steps-20261012-01.tar.gz.001.csv).
