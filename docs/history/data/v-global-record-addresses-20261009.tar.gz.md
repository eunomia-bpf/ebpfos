# v-global-record-addresses-20261009.tar.gz

Recorded 2026-10-10 from `results/v-global-record-addresses-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 11,943,936 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Global-record raw: `results/v-global-record-addresses-20261009.tar.gz` (whole-image
> read comparison, core before/after lowering, source-cell/extraction tests, exact
> compiler binaries/snapshots, baseline rejection and separate KVM logs/comparison).
> Types built from clean `4e3a2f29` plus this rule; WK `151459` stages with previously
> committed `480d7d97`/`b6645c3e` subprogram/packet binaries. Runtime image #108, SHA
> `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
> Initial target-triple and verifier-name harness failures are retained and explained;
> only the final comparison executed 4,096 pairs. WK admission/recovery pending.

Recorded command/input/tool observations:

- `v-global-record-addresses-20261009/cell-tests/twice-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !15, splitDebugInlining: false, nameTableKind: None)
- `v-global-record-addresses-20261009/cell-tests/twice-ir.log`: !70 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-global-record-addresses-20261009/cell-tests/baseline-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !15, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-global-record-addresses-20261009/initial-baseline-native-triple/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-global-record-addresses-20261009/initial-baseline-native-triple/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-global-record-addresses-20261009/whole-read-comparison.json`: changes.llc_count_cores.before=0
- `v-global-record-addresses-20261009/whole-read-comparison.json`: changes.llc_count_cores.after=2
- `v-global-record-addresses-20261009/whole-read-comparison.json`: changes.ftrace_stacktrace_count.before=0
- `v-global-record-addresses-20261009/initial-btf-name/bpf-argument-types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":11,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-global-record-addresses-20261009/initial-btf-name/bpf-kvm.log`: ADMITTED btf=13 functions=6 globals=8 instructions=185
- `v-global-record-addresses-20261009/initial-btf-name/stock-verifier.log`: processed 477 insns (limit 1000000) max_states_per_insn 2 total_states 20 peak_states 20 mark_read 0

The extract contains 22,854 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,433 regular files and read 179 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-global-record-addresses-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-record-addresses-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-record-addresses-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-record-addresses-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-record-addresses-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-record-addresses-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-record-addresses-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-global-record-addresses-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-global-record-addresses-20261009.tar.gz.001.csv](v-global-record-addresses-20261009.tar.gz.001.csv), [v-global-record-addresses-20261009.tar.gz.002.csv](v-global-record-addresses-20261009.tar.gz.002.csv), [v-global-record-addresses-20261009.tar.gz.003.csv](v-global-record-addresses-20261009.tar.gz.003.csv), [v-global-record-addresses-20261009.tar.gz.004.csv](v-global-record-addresses-20261009.tar.gz.004.csv), [v-global-record-addresses-20261009.tar.gz.005.csv](v-global-record-addresses-20261009.tar.gz.005.csv).
