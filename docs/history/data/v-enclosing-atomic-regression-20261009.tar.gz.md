# v-enclosing-atomic-regression-20261009.tar.gz

Recorded 2026-10-10 from `results/v-enclosing-atomic-regression-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 7,380,992 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Enclosing-atomic regression raw: `results/v-enclosing-atomic-regression-20261009.tar.gz`
> (WK fifth loss and raw verifier failure, unchanged core executable sections,
> 7 positive/10 excluded views, separate native/eBPF KVM boots and old-type
> rejection). Uses the compiler repair already pushed in `a03e02b1`; no new rule.
> Compiler binaries are retained in `results/v-wk-type-regressions-20261009.tar.gz`.
> Recovery for all five type regressions is confirmed in the table above.

Recorded command/input/tool observations:

- `v-enclosing-atomic-regression-20261009/host/lifted-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-enclosing-atomic-regression-20261009/host/lifted-ir.log`: !13 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-enclosing-atomic-regression-20261009/host-final/lifted-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-enclosing-atomic-regression-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-enclosing-atomic-regression-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-enclosing-atomic-regression-20261009/baseline/bpf-argument-types.log`: {"call_parameters":19,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":4,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-enclosing-atomic-regression-20261009.tar.gz:artifact-counts`: regular_files=139
- `v-enclosing-atomic-regression-20261009.tar.gz:artifact-counts`: member_bytes=21158181
- `v-enclosing-atomic-regression-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=12

The extract contains 958 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 139 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-enclosing-atomic-regression-20261009.tar.gz.001.csv](v-enclosing-atomic-regression-20261009.tar.gz.001.csv).
