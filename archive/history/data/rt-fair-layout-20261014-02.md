# rt-fair-layout-20261014-02

Recorded 2026-10-10 from `results/rt-fair-layout-20261014-02`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/fair-layout-analysis.md](../../archive/experiments/rt-component-runtime/fair-layout-analysis.md):

> `results/rt-fair-layout-20261014-02/` stops at separate-object linking before
> KVM. The logical source types match, but using the storage-only schema as
> BTF context for the Linux provider changes the read-only eligibility export's
> physical ABI from `(cfs_rq *, u64)` to a scalar argument record. The linker
> correctly refuses. Provider lowering now uses canonical callable BTF; owned
> entry and manager lowering use the new storage schema. No call is coerced or
> prototype check removed. The diagnostic records both actual prototypes.
> The generator was finalized during this attempt's tool build; separate final
> source snapshots and the subsequent reproducible build retain that distinction. The host-tested tool
> compares byte-identical to the final schema build generator.

Recorded command/input/tool observations:

- `rt-fair-layout-20261014-02/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !875, globals: !2225, splitDebugInlining: false, nameTableKind: None)
- `rt-fair-layout-20261014-02/manager-ir.log.gz`: !2231 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2232, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2233, retainedTypes: !2343, globals: !2504, splitDebugInlining: false, nameTableKind: None)
- `rt-fair-layout-20261014-02/manager-ir.log.gz`: !2511 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2512, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2513, retainedTypes: !2514, globals: !3635, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-fair-layout-20261014-02/failure.log.gz`: RuntimeError: entry1-imports: incompatible logical source prototype: v1_vruntime_eligible
- `rt-fair-layout-20261014-02/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-fair-layout-20261014-02/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-fair-layout-20261014-02/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-fair-layout-20261014-02/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/r
- `rt-fair-layout-20261014-02/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/r
- `rt-fair-layout-20261014-02/entry1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-fair-layout-20261014-02/work/compiler/wide-int
- `rt-fair-layout-20261014-02/entry1-types.log.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 150 regular files and read 87 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-fair-layout-20261014-02.001.csv](rt-fair-layout-20261014-02.001.csv).
