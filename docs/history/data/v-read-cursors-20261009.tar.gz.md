# v-read-cursors-20261009.tar.gz

Recorded 2026-10-10 from `results/v-read-cursors-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 13,725,696 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Saved-cursor raw: `results/v-read-cursors-20261009.tar.gz` (whole-image LLVM
> checks, `source-check.json`, `core-observations.json`, contract regressions,
> `differential/`, baseline rejection, compiler snapshots and `observations.json`).
> Core execution and WK admission increase remain unmeasured.

Recorded command/input/tool observations:

- `v-read-cursors-20261009/extracted-read-graphs/changed-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-read-cursors-20261009/extracted-read-graphs/changed-ir.log`: !9 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-read-cursors-20261009/extracted-read-graphs/changed-prepared-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-read-cursors-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-read-cursors-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-read-cursors-20261009/baseline/bpf-argument-types.log`: {"call_parameters":3,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":8,"same_object_pointer_differences":0,"unused_pointer_operands":0}
- `v-read-cursors-20261009/build-evidence/tools/ownership/README.md`: in `summary.tsv` are excluded from crossing counts. A candidate lock/RCU
- `v-read-cursors-20261009/build-evidence/tools/ownership/README.md`: `sync_static.py` reads the pass's `mustlock`, `callmust`, and `function`
- `v-read-cursors-20261009/build-evidence/tools/ownership/README.md`: With `E2_WHOLE_IR=1`, the pass also emits `bulk_access` records for LLVM

The extract contains 11,847 observation/field/table rows from 41 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 909 regular files and read 174 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-read-cursors-20261009/build-evidence/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-cursors-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-cursors-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-cursors-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-read-cursors-20261009.tar.gz.001.csv](v-read-cursors-20261009.tar.gz.001.csv), [v-read-cursors-20261009.tar.gz.002.csv](v-read-cursors-20261009.tar.gz.002.csv), [v-read-cursors-20261009.tar.gz.003.csv](v-read-cursors-20261009.tar.gz.003.csv).
