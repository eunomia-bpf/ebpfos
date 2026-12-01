# rt-registered-entry-unsafe-20261013-01

Recorded 2026-10-10 from `results/rt-registered-entry-unsafe-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/registered-entry-analysis.md](../../archive/experiments/rt-component-runtime/registered-entry-analysis.md):

> Host attempt stopped on
> two unused C++ variables in the negative branch; no guest ran.
> First fixed attempt completed
> native KVM with status 13 / workload 0; compiled KVM was not launched. Its
> current-version blocking scan changed the later old-retirement error from the
> expected stale result to busy. The repaired observer obtains a fresh old scan
> after the registered entry returns. One bounded diagnostic source hold also
> expired in trial 5, returning `-ETIMEDOUT` before its second original call.
> The raw driver reports 288 nominal source calls, but phase tags establish only
> 287 actual source phases. The observer now counts those tags, and diagnostic
> hold polling has the existing 128-read delay in both oracle and BPF fixtures.
> This affects diagnostic scheduling, not Linux work completion or verifier
> budgets. The fresh final guests have every phase and zero timeouts.
> Attempt CSV keeps those failures explicit.

Recorded command/input/tool observations:

- `rt-registered-entry-unsafe-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)
- `rt-registered-entry-unsafe-20261013-01/entry2-ir.log.gz`: !83 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-registered-entry-unsafe-20261013-01/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-registered-entry-unsafe-20261013-01/orchestration.log.gz`: RuntimeError: build-control: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:561:8: error: unused variable 'admitted_ns' [-Werror,-Wunused-variable]
- `rt-registered-entry-unsafe-20261013-01/orchestration.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:229:13: error: unused variable 'previous_registered' [-Werror,-Wunused-variable]
- `rt-registered-entry-unsafe-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-registered-entry-unsafe-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-registered-entry-unsafe-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/r
- `rt-registered-entry-unsafe-20261013-01/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:561:8: error: unused variable 'admitted_ns' [-Werror,-Wunused-variable]
- `rt-registered-entry-unsafe-20261013-01/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:229:13: error: unused variable 'previous_registered' [-Werror,-Wunused-variable]
- `rt-registered-entry-unsafe-20261013-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-registered-entry-unsafe-20261013-01/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 135 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-registered-entry-unsafe-20261013-01.001.csv](rt-registered-entry-unsafe-20261013-01.001.csv).
