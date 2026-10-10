# u-copy-regression-20261010.tar.gz

Recorded 2026-10-10 from `results/u-copy-regression-20261010.tar.gz`. Run date 2026-10-10 (name); lane U; stored allocation 225,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/record-copy-regression/README.md](../../../tests/record-copy-regression/README.md):

> The raw archive `results/u-copy-regression-20261010.tar.gz` contains the small
> original source unit, frozen/corrected units, compiler identities and exact
> build/replay commands. Prepare the original unit with each `units` binary,
> extract its single function, run the frozen `001808Z` lowering stages (use the
> corrected `arg-packets.so` for the corrected variant), then the frozen WK driver
> and BPF codegen. `null-entry.cpp` clones only the diagnostic caller and supplies
> NULL to the second argument; the Linux body stays unchanged. Compile
> `native.c` with the **original** unit's x86 object and `control.cpp` with libbpf.

Recorded command/input/tool observations:

- `u-copy-regression-20261010/host-address/returned-caller-first-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `u-copy-regression-20261010/host-address/returned-caller-first-ir.log`: !29 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `u-copy-regression-20261010/host-address/returned-changed-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-copy-regression-20261010/host-address/bad-link.log`: component unit source type mismatch: root
- `u-copy-regression-20261010/host-address/read-bad-link.log`: component unit source type mismatch: root
- `u-copy-regression-20261010/baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `u-copy-regression-20261010/baseline-types.log`: {"call_parameters":2,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `u-copy-regression-20261010/fixed-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `u-copy-regression-20261010/summary.json`: existing_scalar_packet_suite_passed=true
- `u-copy-regression-20261010/summary.json`: initial_BTF_failures_retained=true
- `u-copy-regression-20261010/wk-identity.json`: compiler.loop-counts.so=6f386daf1b377bdc4678c6f12dc596dd8e0ab4036bf27a819d909b5943c60de3

The extract contains 4,016 observation/field/table rows from 27 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 425 regular files and read 408 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-copy-regression-20261010.tar.gz.001.csv](u-copy-regression-20261010.tar.gz.001.csv).
