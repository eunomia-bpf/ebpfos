# rt-hrtimer-group-20261014-01

Recorded 2026-10-10 from `results/rt-hrtimer-group-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/hrtimer-group-analysis.md](../../archive/experiments/rt-component-runtime/hrtimer-group-analysis.md):

> `results/rt-hrtimer-group-20261014-01/` emits/links both versions, then stops
> at the host controller build before any guest. The C++ compiler already has
> an `_Bool` macro, and Linux's actual const clock-base fields delete whole-record
> assignment. The controller header temporarily preserves/restores bool macro
> spellings and reads only the mutable observation subobject from the state map.
> The exact Linux declarations and compiled source inputs are retained.

Recorded command/input/tool observations:

- `rt-hrtimer-group-20261014-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !295, splitDebugInlining: false, nameTableKind: None)
- `rt-hrtimer-group-20261014-01/entry2-ir.log.gz`: !322 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-hrtimer-group-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !295, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-hrtimer-group-20261014-01/failure.log.gz`: RuntimeError: build-control: In file included from /workspaces/repository/archive/experiments/rt-component-runtime/hrtimer_control.cpp:19:
- `rt-hrtimer-group-20261014-01/failure.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/hrtimer_component.h:8:9: error: '_Bool' macro redefined [-Werror,-Wmacro-redefined]
- `rt-hrtimer-group-20261014-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-hrtimer-group-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/wor
- `rt-hrtimer-group-20261014-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/wor
- `rt-hrtimer-group-20261014-01/v2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/compiler/lo
- `rt-hrtimer-group-20261014-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/entry1-prepared.bc"], "rc": 0}
- `rt-hrtimer-group-20261014-01/component1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/context1.bc", "-o", "/workspaces/repository/results/rt-hrtimer-group-20261014-01/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 183 regular files and read 122 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-hrtimer-group-20261014-01.001.csv](rt-hrtimer-group-20261014-01.001.csv).
