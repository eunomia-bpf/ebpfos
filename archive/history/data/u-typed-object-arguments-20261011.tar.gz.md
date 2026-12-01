# u-typed-object-arguments-20261011.tar.gz

Recorded 2026-10-10 from `results/u-typed-object-arguments-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/typed-object-arguments-20261011.md](../../archive/experiments/u-imports/typed-object-arguments-20261011.md):

> Raw: `results/u-typed-object-arguments-20261011/`, retained compressed alongside
> its archive manifest. Four affected controls only; no whole-image batch or
> canonical input copy. LLVM 18.1.3; four vCPUs; kernel `094d11884` plus the existing
> private execution carrier. The carrier is a diagnostic, not the kernel gitlink.
> Identities,
> verdicts/messages,
> 64 comparisons.

Recorded command/input/tool observations:

- `u-typed-object-arguments-20261011/host-controls/ambiguous-after.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `u-typed-object-arguments-20261011/host-controls/ambiguous-after.log`: !9 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `u-typed-object-arguments-20261011/host-controls/ambiguous-before.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-typed-object-arguments-20261011/baseline-legacy-read-tests.log`: AssertionError: {'read_chain_loads': 78}
- `u-typed-object-arguments-20261011/candidate.serial.log`: libbpf: prog 'control': BPF program load failed: -EINVAL
- `u-typed-object-arguments-20261011/baseline-legacy-type-tests.log`: raise RuntimeError(result.stdout + result.stderr)
- `u-typed-object-arguments-20261011/candidate.serial.log`: FUNCTION file=invalid-writer.o name=__bpf_lru_node_move_to_free linkage=1
- `u-typed-object-arguments-20261011/writer-types-final.log`: {"call_parameters":0,"container_relations":0,"field_accesses":116,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":16,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":127,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"typed_object_parameters":3,"unused_pointer_operands":0,"user_address_copies":0}
- `u-typed-object-arguments-20261011/writer-types-verified.log`: {"call_parameters":3,"container_relations":0,"field_accesses":116,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":16,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":127,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-typed-object-arguments-20261011/writer-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":116,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":2,"integer_pointer_values":16,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":127,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"typed_object_parameters":3,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 454 regular files and read 269 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-typed-object-arguments-20261011.tar.gz.001.csv](u-typed-object-arguments-20261011.tar.gz.001.csv).
