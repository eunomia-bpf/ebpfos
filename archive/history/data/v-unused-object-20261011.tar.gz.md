# v-unused-object-20261011.tar.gz

Recorded 2026-10-10 from `results/v-unused-object-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/UNUSED-OBJECT-ABI-20261011.md](../../../experiments/v-verifier/UNUSED-OBJECT-ABI-20261011.md):

> Raw `results/v-unused-object-20261011/`, compressed as
> `results/v-unused-object-20261011.tar.gz`, retains compiler snapshots, the
> selected Linux unit, failed/final diagnostics, objects and complete KVM logs.
> Canonical IR/BTF/images are referenced in place.
> Key data,
> paired observations.

Recorded command/input/tool observations:

- `v-unused-object-20261011/host/layout-mismatch-before.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-unused-object-20261011/host/layout-mismatch-before.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-unused-object-20261011/host/wide-unused-after.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-unused-object-20261011/UNUSED-OBJECT-ABI-20261011.md`: object build for control BTF also failed before argument lowering; native
- `v-unused-object-20261011/UNUSED-OBJECT-ABI-20261011.md`: selected Linux unit, failed/final diagnostics, objects and complete KVM logs.
- `v-unused-object-20261011/UNUSED-OBJECT-ABI-20261011.md`: | Compiler rule | Functions newly admitted | Differential test |
- `v-unused-object-20261011/UNUSED-OBJECT-ABI-20261011.md`: | Do not add typed-object declaration tags to inputs with only debug uses; preserve their existing argument lowering | Focused `bad_inode_rename2` restored to five slots and independent admission. WK full-round recovery pending; previously admitted, so no additional whole-image gain claimed | 8,192 separate native/eBPF KVM pairs, zero differences; four generic exports independently verified |
- `v-unused-object-20261011/UNUSED-OBJECT-ABI-20261011.md`: arguments are not supported`; the repair leaves unused inputs untagged.
- `v-unused-object-20261011/host/repeat.log`: {"call_parameters":0,"container_relations":0,"field_accesses":11,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":9,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-unused-object-20261011/host/ambiguous-lower.log`: {"call_parameters":7,"container_relations":0,"field_accesses":12,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":10,"prototypes":0,"read_chain_loads":6,"same_object_pointer_differences":0,"typed_object_parameters":2,"unused_pointer_operands":0,"user_address_copies":0}
- `v-unused-object-20261011/driver-before-lowering/linux-compile.log`: "diagnostic": "error: <unknown>:0:0: in function bad_inode_rename2 i32 (ptr, ptr, ptr, ptr, ptr, i32): stack arguments are not supported\n\n"

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 209 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-unused-object-20261011/UNUSED-OBJECT-ABI-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-unused-object-20261011.tar.gz.001.csv](v-unused-object-20261011.tar.gz.001.csv).
