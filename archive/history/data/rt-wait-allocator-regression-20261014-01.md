# rt-wait-allocator-regression-20261014-01

Recorded 2026-10-10 from `results/rt-wait-allocator-regression-20261014-01`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/wait-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/wait-analysis.md):

> Final raw: `results/rt-busybox-wait-20261014-14/`. Fresh prior raw:
> `results/rt-wait-allocator-regression-20261014-01/`. Both retain compiler,
> source, object, authority, command, verifier, serial and differential outputs.
> Execution identity records the reused L1 image:
> Linux 7.1.8 #6, Clang/LLD 18.1.3, four vCPUs, 1 GiB, bzImage
> `a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
> It has the existing generic verifier extensions and exclusive synchronous
> tracing substrate, from retained source `afcb9745d94aecc2c106f8908342d2ff27172d3b`.
> It is not an unmodified stock kernel or the current WK image. No new
> compiler/kernel rule, KOperation, native registration or whole-image batch
> is introduced. WK owns the wider current-checker measurement.

Recorded command/input/tool observations:

- `rt-wait-allocator-regression-20261014-01/component2-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !344, globals: !828, splitDebugInlining: false, nameTableKind: None)
- `rt-wait-allocator-regression-20261014-01/component2-ir.log.gz`: !873 = distinct !DICompileUnit(language: DW_LANG_C11, file: !874, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !875, retainedTypes: !940, globals: !1007, splitDebugInlining: false, nameTableKind: None)
- `rt-wait-allocator-regression-20261014-01/component2-ir.log.gz`: !1014 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1015, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1016, retainedTypes: !1569, globals: !6009, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `rt-wait-allocator-regression-20261014-01/component2-ir.log.gz`: !1516 = !DIEnumerator(name: "___GFP_RETRY_MAYFAIL_BIT", value: 14)
- `rt-wait-allocator-regression-20261014-01/component2-ir.log.gz`: !1517 = !DIEnumerator(name: "___GFP_NOFAIL_BIT", value: 15)
- `rt-wait-allocator-regression-20261014-01/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-wait-allocator-regression-20261014-01/allocator2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-wait-allocator-regression-20261014-01/work/compiler/fences.so", "-load-pass-plugin=/workspace
- `rt-wait-allocator-regression-20261014-01/allocator2-types.log.gz`: {"call_parameters":5,"container_argument_contracts":0,"container_relations":0,"field_accesses":30,"fixed_memory_equalities":3,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":18,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-wait-allocator-regression-20261014-01/native/native-pelt-observer-verifier.log.gz`: processed 57 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `rt-wait-allocator-regression-20261014-01/native/rt_allocator_before-verifier.log.gz`: processed 119 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `rt-wait-allocator-regression-20261014-01/native/rt_allocator_after-verifier.log.gz`: processed 4778 insns (limit 1000000) max_states_per_insn 17 total_states 49 peak_states 28 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 360 regular files and read 249 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-wait-allocator-regression-20261014-01/compiled/allocator-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wait-allocator-regression-20261014-01/compiled/allocator-removal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wait-allocator-regression-20261014-01/compiled/final-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wait-allocator-regression-20261014-01/compiled/secondary-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wait-allocator-regression-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wait-allocator-regression-20261014-01/compiled/counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wait-allocator-regression-20261014-01/compiled/allocator-counts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-wait-allocator-regression-20261014-01/compiled/secondary-programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

48 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-wait-allocator-regression-20261014-01.001.csv](rt-wait-allocator-regression-20261014-01.001.csv), [rt-wait-allocator-regression-20261014-01.002.csv](rt-wait-allocator-regression-20261014-01.002.csv).
