# rt-time-layout-20261013-01

Recorded 2026-10-10 from `results/rt-time-layout-20261013-01`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/README.md](../../archive/experiments/rt-component-runtime/README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/run_time.py --layout --out results/rt-time-layout-new
> python3 archive/experiments/rt-component-runtime/run_time.py --effects --out results/rt-time-layout-regression-new
> python3 archive/experiments/rt-component-runtime/extract_time_layout.py --run results/rt-time-layout-new --first results/rt-time-layout-20261013-02 --regression results/rt-time-layout-regression-new --attempts results/rt-time-layout-20261013-01
> ```

Recorded command/input/tool observations:

- `rt-time-layout-20261013-01/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !62, splitDebugInlining: false, nameTableKind: None)
- `rt-time-layout-20261013-01/entry2-ir.log.gz`: !88 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-time-layout-20261013-01/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-time-layout-20261013-01/failure.log.gz`: RuntimeError: build-control: 89:7: error: use of undeclared identifier 'component_owned'
- `rt-time-layout-20261013-01/failure.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/time_control.cpp:89:60: error: use of undeclared identifier 'component_owned'
- `rt-time-layout-20261013-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-time-layout-20261013-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-time-layout-20261013-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-time-layout-20261013-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/r
- `rt-time-layout-20261013-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/r
- `rt-time-layout-20261013-01/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/time_control.cpp:195:2: error: expected '}'
- `rt-time-layout-20261013-01/v2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/compiler/loop-counts.so
- `rt-time-layout-20261013-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-time-layout-20261013-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-time-layout-20261013-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-time-layout-20261013-01/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 174 regular files and read 112 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-time-layout-20261013-01.001.csv](rt-time-layout-20261013-01.001.csv).
