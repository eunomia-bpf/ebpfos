# v-stored-address-abi-20261011.tar.gz

Recorded 2026-10-10 from `results/v-stored-address-abi-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/STORED-ADDRESS-ABI-20261011.md](../../../experiments/v-verifier/STORED-ADDRESS-ABI-20261011.md):

> Raw `results/v-stored-address-abi-20261011/` is retained compressed as
> `results/v-stored-address-abi-20261011.tar.gz`; digest is in the CSV. It retains
> the initial 14-instruction rejection and the old/new plugin-order controls.
> Rebuilding both helper consumers fixes the mixed snapshot. The rule adds no
> pointer, ownership or write contract; canonical inputs remain in place.

Recorded command/input/tool observations:

- `v-stored-address-abi-20261011/final-host/returned-caller-first-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-stored-address-abi-20261011/final-host/returned-caller-first-ir.log`: !30 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-stored-address-abi-20261011/final-host/returned-changed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-stored-address-abi-20261011/final-host/bad-link.log`: component unit source type mismatch: root
- `v-stored-address-abi-20261011/final-host/read-bad-link.log`: component unit source type mismatch: root
- `v-stored-address-abi-20261011/HUF_DecompressFastArgs_init-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-stored-address-abi-20261011/HUF_DecompressFastArgs_init-baseline-types.log`: {"call_parameters":1,"container_relations":0,"field_accesses":20,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":22,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-stored-address-abi-20261011/HUF_DecompressFastArgs_init-candidate-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-stored-address-abi-20261011/raw-manifest.json`: source/tools/ownership/ir_pass.cpp.size=39554
- `v-stored-address-abi-20261011/raw-manifest.json`: tools/loop-counts.so.sha256=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `v-stored-address-abi-20261011/raw-manifest.json`: tools/loop-counts.so.size=129480

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3,351 regular files and read 1,325 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-stored-address-abi-20261011.tar.gz.001.csv](v-stored-address-abi-20261011.tar.gz.001.csv), [v-stored-address-abi-20261011.tar.gz.002.csv](v-stored-address-abi-20261011.tar.gz.002.csv).
