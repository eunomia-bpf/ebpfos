# rt-program-retention-unsafe-20261013-02

Recorded 2026-10-10 from `results/rt-program-retention-unsafe-20261013-02`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/program-retention-analysis.md](../../archive/experiments/rt-component-runtime/program-retention-analysis.md):

> Three host attempts ran no guest:
> 01 missed the historical
> wrapper's local header path;
> 02 used a C++ struct
> name hidden by the same-named diagnostic variable;
> 03 left a timing variable
> unused in the negative branch. The fixes affect test preparation. The first
> post-KVM extraction tried an outer run archive instead of the existing direct
> work archive when reading providers. The repaired reader streams the two
> selected objects from that archive; neither completed guest was repeated.
> The diagnostic is retained under the fixed raw root.

Recorded command/input/tool observations:

- `rt-program-retention-unsafe-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)
- `rt-program-retention-unsafe-20261013-02/entry2-ir.log.gz`: !83 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-program-retention-unsafe-20261013-02/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !56, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-program-retention-unsafe-20261013-02/orchestration.log.gz`: RuntimeError: build-control: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:230:23: error: must use 'struct' tag to refer to type 'rt_program_hold' in this scope
- `rt-program-retention-unsafe-20261013-02/orchestration.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:235:3: error: must use 'struct' tag to refer to type 'rt_program_hold' in this scope
- `rt-program-retention-unsafe-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-program-retention-unsafe-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspa
- `rt-program-retention-unsafe-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspa
- `rt-program-retention-unsafe-20261013-02/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:230:23: error: must use 'struct' tag to refer to type 'rt_program_hold' in this scope
- `rt-program-retention-unsafe-20261013-02/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/reference_control.cpp:235:3: error: must use 'struct' tag to refer to type 'rt_program_hold' in this scope
- `rt-program-retention-unsafe-20261013-02/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-program-retention-unsafe-20261013-02/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 131 regular files and read 77 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-program-retention-unsafe-20261013-02.001.csv](rt-program-retention-unsafe-20261013-02.001.csv).
