# rt-placement-group-20261014-01.tar.gz

Recorded 2026-10-10 from `results/rt-placement-group-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/placement-group-analysis.md](../../archive/experiments/rt-component-runtime/placement-group-analysis.md):

> `results/rt-placement-group-20261014-01/` stops before KVM: the weak zero slice
> lands in `.bss`, while Linux's original is in `.data`. The ordinary ELF linker
> refuses the section mismatch. Using the original section repairs preparation.
> A pre-build review also removes an inherited avg-only postcondition:
> `place_entity` can move the zero point after the average was computed. Its
> initial controller and correction are retained.

Recorded command/input/tool observations:

- `rt-placement-group-20261014-01/entry1-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !115, globals: !288, splitDebugInlining: false, nameTableKind: None)
- `rt-placement-group-20261014-01/entry1-ir.log.gz`: !319 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `rt-placement-group-20261014-01/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !865, globals: !2181, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-placement-group-20261014-01/link-component1.log.gz`: libbpf: global 'v1_sysctl_sched_base_slice': section mismatch 4 vs 10
- `rt-placement-group-20261014-01/failure.log.gz`: RuntimeError: link-component1: libbpf: global 'v1_sysctl_sched_base_slice': section mismatch 4 vs 10
- `rt-placement-group-20261014-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-placement-group-20261014-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-placement-group-20261014-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-placement-group-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-202
- `rt-placement-group-20261014-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-202
- `rt-placement-group-20261014-01/entry1-types.log.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-placement-group-20261014-01/entry1-prepare.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-placement-group-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-placement-group-20261014-01/work/entry1-bound.bc", "-o", "/workspaces/repository/results/rt-placement-group-20261014-01/work/entry1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 130 regular files and read 78 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-placement-group-20261014-01.tar.gz.001.csv](rt-placement-group-20261014-01.tar.gz.001.csv).
