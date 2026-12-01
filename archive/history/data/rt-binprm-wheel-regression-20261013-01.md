# rt-binprm-wheel-regression-20261013-01

Recorded 2026-10-10 from `results/rt-binprm-wheel-regression-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt binprm wheel regression 20261013 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-binprm-wheel-regression-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !34, splitDebugInlining: false, nameTableKind: None)
- `rt-binprm-wheel-regression-20261013-01/entry2-ir.log.gz`: !60 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-binprm-wheel-regression-20261013-01/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-binprm-wheel-regression-20261013-01/context.json.gz`: load_failure=true
- `rt-binprm-wheel-regression-20261013-01/build-control.log.gz`: {"argv": ["clang++-18", "-O2", "-Wall", "-Wextra", "-Werror", "-static", "-pthread", "-Wl,--gc-sections", "-I", "/workspaces/repository/archive/experiments/rt-component-runtime", "-DRT_OWNER_EFFECTS", "-DRT_OWNER_MIGRATION", "-DRT_WHEEL_LAYOUT", "-DRT_OWNER_ARRIVALS", "-DRT_WHEEL_LOAD_FAILURE", "-DRT_WHEEL_PREPARED_ABORT", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/workspaces/repository/kernel/tools/include", "/workspaces/repository/archive/experiments/rt-component-runtime/wheel_control.cpp", "/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/load-native.o", "/workspaces/repository/results/rt-binprm-wheel-regr
- `rt-binprm-wheel-regression-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-binprm-wheel-regression-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-binprm-wheel-regression-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-binprm-wheel-regression-20261013-01/v2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/res
- `rt-binprm-wheel-regression-20261013-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-binprm-wheel-regression-20261013-01/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 341 regular files and read 124 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-binprm-wheel-regression-20261013-01.001.csv](rt-binprm-wheel-regression-20261013-01.001.csv).
