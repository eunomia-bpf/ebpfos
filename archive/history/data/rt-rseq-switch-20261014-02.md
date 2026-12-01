# rt-rseq-switch-20261014-02

Recorded 2026-10-10 from `results/rt-rseq-switch-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt rseq switch 20261014 02. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-rseq-switch-20261014-02/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !85, globals: !161, splitDebugInlining: false, nameTableKind: None)
- `rt-rseq-switch-20261014-02/component2-ir.log.gz`: !185 = distinct !DICompileUnit(language: DW_LANG_C11, file: !186, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-rseq-switch-20261014-02/component2-ir.log.gz`: !188 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-rseq-switch-20261014-02/component2-ir.log.gz`: !634 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !635}
- `rt-rseq-switch-20261014-02/component2-ir.log.gz`: !1396 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1397}
- `rt-rseq-switch-20261014-02/provider1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/wide-int
- `rt-rseq-switch-20261014-02/provider1-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-rseq-switch-20261014-02/provider2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/wide-int
- `rt-rseq-switch-20261014-02/provider1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/r
- `rt-rseq-switch-20261014-02/provider2-idioms.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/sections.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/clamp.so", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/compiler/fences.so", "-passes=ebpfos-source-loop-progress,u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/results/rt-rseq-switch-20261014-02/work/source2.bc", "-o", "/
- `rt-rseq-switch-20261014-02/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-rseq-switch-20261014-02/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-rseq-switch-20261014-02/work/closure1.bc", "-o", "/workspaces/repository/results/rt-rseq-switch-20261014-02/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 203 regular files and read 74 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-rseq-switch-20261014-02.001.csv](rt-rseq-switch-20261014-02.001.csv).
