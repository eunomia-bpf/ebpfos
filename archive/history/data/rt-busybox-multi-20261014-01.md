# rt-busybox-multi-20261014-01

Recorded 2026-10-10 from `results/rt-busybox-multi-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/multi-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/multi-analysis.md):

> The earlier `results/rt-busybox-multi-20261014-01/` stops at the host controller
> build: C++ requires `struct rt_native_state` where the exported variable hides
> the bare tag name. It receives no KVM credit. The first extraction of run02
> also stops because reused source skips selection and has no `calls.tsv`
> sidecar. The report now reads the captured LLVM source when that sidecar is
> absent, retaining external-versus-local direct-edge reporting. This is a
> reporting repair; it changes neither compiled input nor admission. Both the
> normal sidecar path and the reused-source path remain covered by completed
> runs. The raw extraction failure is retained with run02.

Recorded command/input/tool observations:

- `rt-busybox-multi-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !344, globals: !828, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-multi-20261014-01/component2-ir.log.gz`: !873 = distinct !DICompileUnit(language: DW_LANG_C11, file: !874, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !875, retainedTypes: !940, globals: !1007, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-multi-20261014-01/component2-ir.log.gz`: !1014 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1015, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1016, retainedTypes: !1569, globals: !6009, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-busybox-multi-20261014-01/component2-ir.log.gz`: !1516 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-busybox-multi-20261014-01/component2-ir.log.gz`: !1517 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-busybox-multi-20261014-01/manager-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/runtime-compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/runtime-compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/runtime-compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/runtime-compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/runtime-compiler/identities.so", "-load-pass-plugin=/workspaces/repository/
- `rt-busybox-multi-20261014-01/secondary2-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/lo
- `rt-busybox-multi-20261014-01/closure1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-multi-20261014-01/work/closure1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-multi-20261014-01/work/closure1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-multi-20261014-01/secondary2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/compi
- `rt-busybox-multi-20261014-01/secondary2-types.log.gz`: {"call_parameters":7,"container_argument_contracts":0,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":2,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-busybox-multi-20261014-01/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-multi-20261014-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-busybox-multi-20261014-01/work/context1.bc", "-o", "/workspaces/repository/results/rt-busybox-multi-20261014-01/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 137 regular files and read 102 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-multi-20261014-01.001.csv](rt-busybox-multi-20261014-01.001.csv).
