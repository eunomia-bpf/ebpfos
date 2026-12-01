# rt-entry-set-percpu-20261013-02.tar.gz

Recorded 2026-10-10 from `results/rt-entry-set-percpu-20261013-02.tar.gz`. Run date 2026-10-13 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/README.md](../../archive/experiments/rt-component-runtime/README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/run_entry_set.py --percpu --out results/NEW-RUN
> python3 archive/experiments/rt-component-runtime/run_entry_set.py --runtime-handover --out results/NEW-REGRESSION
> python3 archive/experiments/rt-component-runtime/extract_entry_set_percpu.py \
>   --run results/NEW-RUN --syntax-failure results/rt-entry-set-percpu-20261013-01 \
>   --linkage-failure results/rt-entry-set-percpu-20261013-02 \
>   --entry-failure results/rt-entry-set-percpu-20261013-03 --regression results/NEW-REGRESSION
> ```

Recorded command/input/tool observations:

- `rt-entry-set-percpu-20261013-02/entry2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !81, splitDebugInlining: false, nameTableKind: None)
- `rt-entry-set-percpu-20261013-02/entry2-ir.log.gz`: !120 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-entry-set-percpu-20261013-02/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !81, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-entry-set-percpu-20261013-02/failure.log.gz`: RuntimeError: build-control: In file included from /workspaces/repository/archive/experiments/rt-component-runtime/entry_set_control.cpp:21:
- `rt-entry-set-percpu-20261013-02/failure.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/pcpu_percpu_storage.h:22:16: error: cannot initialize a variable of type 'void *(*)(const void *, const void *, unsigned int)' with an rvalue of type 'void *'
- `rt-entry-set-percpu-20261013-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-entry-set-percpu-20261013-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-perc
- `rt-entry-set-percpu-20261013-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-perc
- `rt-entry-set-percpu-20261013-02/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/entry_set_control.cpp:152:218: error: cannot cast from type 'struct rt_pcpu_old_map' to pointer type 'const void *'
- `rt-entry-set-percpu-20261013-02/build-control.log.gz`: /workspaces/repository/archive/experiments/rt-component-runtime/entry_set_control.cpp:152:244: error: cannot cast from type 'struct rt_pcpu_new_map' to pointer type 'const void *'
- `rt-entry-set-percpu-20261013-02/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-entry-set-percpu-20261013-02/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 142 regular files and read 81 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-entry-set-percpu-20261013-02.tar.gz.001.csv](rt-entry-set-percpu-20261013-02.tar.gz.001.csv).
