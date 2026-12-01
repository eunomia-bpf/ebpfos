# rt-wheel-component-20261013-03

Recorded 2026-10-10 from `results/rt-wheel-component-20261013-03`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt wheel component 20261013 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-wheel-component-20261013-03/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !28, splitDebugInlining: false, nameTableKind: None)
- `rt-wheel-component-20261013-03/entry2-ir.log.gz`: !54 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-wheel-component-20261013-03/v2-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-wheel-component-20261013-03/failure.log.gz`: command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-pthread','-Wl,--gc-sections','-I',HERE,*(['-DRT_OWNER_EFFECTS'] if a.effects else []),*(['-DRT_OWNER_MIGRATION','-DRT_TIME_LAYOUT'] if a.layout else []),*(['-DRT_OWNER_ARRIVALS'] if a.arrivals else []),*(['-DRT_TIME_LOAD_FAILURE'] if a.load_failure else []),*(['-DRT_TIME_PREPARED_ABORT'] if a.prepared_abort else []),*includes,HERE/(component+'_control.cpp'),*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'build-control')
- `rt-wheel-component-20261013-03/failure.log.gz`: RuntimeError: build-control: _owner;
- `rt-wheel-component-20261013-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-wheel-component-20261013-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-wheel-component-20261013-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-wheel-component-20261013-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-202
- `rt-wheel-component-20261013-03/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-202
- `rt-wheel-component-20261013-03/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/wheel_control.cpp:60:471: error: must use 'struct' tag to refer to type 'rt_wheel_hold' in this scope
- `rt-wheel-component-20261013-03/v2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work
- `rt-wheel-component-20261013-03/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wheel-component-20261013-03/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-wheel-component-20261013-03/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-wheel-component-20261013-03/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 270 regular files and read 103 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-wheel-component-20261013-03.001.csv](rt-wheel-component-20261013-03.001.csv).
