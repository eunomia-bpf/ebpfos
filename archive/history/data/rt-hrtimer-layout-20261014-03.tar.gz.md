# rt-hrtimer-layout-20261014-03.tar.gz

Recorded 2026-10-10 from `results/rt-hrtimer-layout-20261014-03.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md](../../archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md):

> - `results/rt-hrtimer-layout-20261014-01/`: no guest. The original generator
>   refuses a numeric anonymous union beside a pointer. The first repaired
>   walk then emits illegal assignments to const fields. Both exact diagnostics,
>   generator versions and emitted C are retained.
> - `results/rt-hrtimer-layout-20261014-02/`: no guest. Complete migration emission
>   exceeds the unchanged BPF stack limit; preflight and small copy subprograms
>   repair value liveness.
> - `results/rt-hrtimer-layout-20261014-03/`: no guest. A component merely declares
>   its external owned storage, so ELF linking finds no BTF global definition.
>   Real per-component map definitions fix preparation. A pre-build anonymous
>   union-anchor correction and its actual tool source are separately retained.
> - `results/rt-hrtimer-layout-20261014-04/`: one native guest executes all 152
>   requests. The first attempted external next-timer injection is NULL for an
>   empty queue and correctly migrates; the test's expected refusal is wrong.
>   Its two diagnostic failures remain in the verdict. The corrected injection
>   uses the other allocation's always-present timer/base link.
> - `results/rt-hrtimer-layout-20261014-05/`: the corrected native guest passes.
>   The compiled manager rejects after 2,906 processed instructions: moving the
>   NULL checks solely into validation cannot establish a non-NULL target in
>   its caller before the reserved-field store. It executes no compiled timer
>   entry. The final generator restores public-root checks.
> - Final `-06` rebuilds the generator, migration, complete manager and native
>   control,  [context excerpt ends]

Recorded command/input/tool observations:

- `rt-hrtimer-layout-20261014-03/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !95, globals: !303, splitDebugInlining: false, nameTableKind: None)
- `rt-hrtimer-layout-20261014-03/entry1-ir.log.gz`: !327 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-hrtimer-layout-20261014-03/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !875, globals: !2225, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-hrtimer-layout-20261014-03/link-component1.log.gz`: libbpf: failed to find BTF info for global/extern symbol 'rt_hrtimer_layout_old'
- `rt-hrtimer-layout-20261014-03/failure.log.gz`: RuntimeError: link-component1: libbpf: failed to find BTF info for global/extern symbol 'rt_hrtimer_layout_old'
- `rt-hrtimer-layout-20261014-03/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-hrtimer-layout-20261014-03/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-
- `rt-hrtimer-layout-20261014-03/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-
- `rt-hrtimer-layout-20261014-03/entry1-types.log.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":2,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-hrtimer-layout-20261014-03/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-hrtimer-layout-20261014-03/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 161 regular files and read 91 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-hrtimer-layout-20261014-03.tar.gz.001.csv](rt-hrtimer-layout-20261014-03.tar.gz.001.csv).
