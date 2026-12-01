# rt-loaded-exports-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-loaded-exports-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/loaded-analysis.md](../../archive/experiments/rt-component-runtime/loaded-analysis.md):

> Raw runs are `results/rt-loaded-exports-20261012-01/` through `-04/`,
> untracked. Build/pass logs, emitted objects/IR, type contracts and reports,
> KVM serial/commands, admission/function records, role refusals and full
> per-call state outputs are compressed. The extract retains
> every attempt outcome and the final key records; it is below 1 MB.

Recorded command/input/tool observations:

- `rt-loaded-exports-20261012-01/runtime-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `rt-loaded-exports-20261012-01/runtime-ir.log.gz`: !37 = distinct !DICompileUnit(language: DW_LANG_C11, file: !38, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `rt-loaded-exports-20261012-01/runtime-ir.log.gz`: !41 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-loaded-exports-20261012-01/component-ir.log.gz`: !979 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-loaded-exports-20261012-01/component-ir.log.gz`: !980 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-loaded-exports-20261012-01/component-refine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/induction.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/loop-counts.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/scaled.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/rounded.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/identities.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-
- `rt-loaded-exports-20261012-01/component-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work
- `rt-loaded-exports-20261012-01/component-types.log.gz`: {"call_parameters":4,"container_relations":0,"field_accesses":22,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":23,"prototypes":0,"read_chain_loads":14,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-loaded-exports-20261012-01/failure.log.gz`: RuntimeError: control: /workspaces/repository/tools/componentizer/component_link/loaded_exports.cpp:41:13: error: functional-style cast from 'const struct btf_type *' to 'btf_func_linkage' is not allowed
- `rt-loaded-exports-20261012-01/failure.log.gz`: 1 error generated.
- `rt-loaded-exports-20261012-01/runtime-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-loaded-exports-20261012-01/work/compi

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 111 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-loaded-exports-20261012-01.tar.gz.001.csv](rt-loaded-exports-20261012-01.tar.gz.001.csv).
