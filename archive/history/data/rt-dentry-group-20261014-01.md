# rt-dentry-group-20261014-01

Recorded 2026-10-10 from `results/rt-dentry-group-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt dentry group 20261014 01. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-dentry-group-20261014-01/manager-ir.log.gz`: !9 = distinct !DICompileUnit(language: DW_LANG_C11, file: !10, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !11, retainedTypes: !865, globals: !2181, splitDebugInlining: false, nameTableKind: None)
- `rt-dentry-group-20261014-01/manager-ir.log.gz`: !2185 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2186, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2187, retainedTypes: !2188, globals: !3309, splitDebugInlining: false, nameTableKind: None)
- `rt-dentry-group-20261014-01/manager-ir.log.gz`: !3321 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3322, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !3323, retainedTypes: !3329, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-dentry-group-20261014-01/v1-ir.log.gz`: !2775 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !2768, file: !2721, line: 100, baseType: !2776, size: 64, offset: 128)
- `rt-dentry-group-20261014-01/v1-ir.log.gz`: !6278 = !DIEnumerator(name: "FS_CONTEXT_FAILED", value: 6)
- `rt-dentry-group-20261014-01/entry1-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-dentry-group-20261014-01/work/entry1-types.bc", "-o", "/workspaces/repository/results/rt-dentry-group-20261014-01/work/entry1-assembly-requirements.bc"], "rc": 0}
- `rt-dentry-group-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/comp
- `rt-dentry-group-20261014-01/entry1-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/comp
- `rt-dentry-group-20261014-01/entry1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-dentry-group-20261014-01/work/compiler/wi
- `rt-dentry-group-20261014-01/entry1-types.log.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-dentry-group-20261014-01/failure.log.gz`: RuntimeError: entry1-imports: incompatible logical source prototype: v1_d_flags_for_inode

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 215 regular files and read 76 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-dentry-group-20261014-01.001.csv](rt-dentry-group-20261014-01.001.csv).
