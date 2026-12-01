# rt-fair-group-20261014-02.tar.gz

Recorded 2026-10-10 from `results/rt-fair-group-20261014-02.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/fair-group-analysis.md](../../archive/experiments/rt-component-runtime/fair-group-analysis.md):

> `results/rt-fair-group-20261014-02/` passes the separate-object contracts,
> then catches a controller build conflict. Internal tools headers define
> different `u64`/`s64`, `atomic_t` and `list_head` declarations from the actual
> Linux BTF. Giving UAPI headers precedence keeps the exact generated source
> declarations in the controller. No guest runs in that attempt.

Recorded command/input/tool observations:

- `rt-fair-group-20261014-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !275, splitDebugInlining: false, nameTableKind: None)
- `rt-fair-group-20261014-02/entry2-ir.log.gz`: !302 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-fair-group-20261014-02/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !275, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-fair-group-20261014-02/failure.log.gz`: RuntimeError: build-control: mponent.h:4:
- `rt-fair-group-20261014-02/failure.log.gz`: /workspaces/repository/results/rt-fair-group-20261014-02/work/fair_types.h:45:3: error: typedef redefinition with different types ('struct atomic_t' vs 'struct atomic_t')
- `rt-fair-group-20261014-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-fair-group-20261014-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-fair-group-20261014-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-fair-group-20261014-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/roundtr
- `rt-fair-group-20261014-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/roundtr
- `rt-fair-group-20261014-02/v2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/compiler/loop-counts.so", "-p
- `rt-fair-group-20261014-02/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-fair-group-20261014-02/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-fair-group-20261014-02/work/entry1-prepared.bc"], "rc": 0}
- `rt-fair-group-20261014-02/component1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-group-20261014-02/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-fair-group-20261014-02/work/context1.bc", "-o", "/workspaces/repository/results/rt-fair-group-20261014-02/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 183 regular files and read 122 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-fair-group-20261014-02.tar.gz.001.csv](rt-fair-group-20261014-02.tar.gz.001.csv).
