# v-wk-type-regressions-20261009.tar.gz

Recorded 2026-10-10 from `results/v-wk-type-regressions-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 28,090,368 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Regression-repair raw: `results/v-wk-type-regressions-20261009.tar.gz`
> (WK failures, four compiler comparisons, focused tests, separate native/eBPF
> KVM boots and both baseline rejections, frozen compiler sources/binaries).
> Compiler base `46c9f111` plus these repairs; execution image #108. Recovery is confirmed in the table above. Existing writer tests fail identically before/after on
> `hidden_pointer` and `partial_union`; those diagnostics are retained.

Recorded command/input/tool observations:

- `v-wk-type-regressions-20261009/differential/bpf-instructions.log`: 0.	Program arguments: opt-18 -load-pass-plugin /workspaces/repository/.build/v-wk-type-regressions-20261009/new-compiler/assembly.so -load-pass-plugin /workspaces/repository/.build/v-wk-type-regressions-20261009/new-compiler/kop-bindings.so -passes=ebpfos-koperation-bindings,p-x86-lower,verify /workspaces/repository/.build/v-wk-type-regressions-20261009/differential/bpf.bc -o /workspaces/repository/.build/v-wk-type-regressions-20261009/differential/instructions.bc
- `v-wk-type-regressions-20261009/native-atomic-regressions/lifted-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-wk-type-regressions-20261009/native-atomic-regressions/lifted-ir.log`: !12 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-wk-type-regressions-20261009/11650-libbpf.log`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `v-wk-type-regressions-20261009/11650-libbpf.log`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `v-wk-type-regressions-20261009/11650-assembly.log`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261009T121314Z/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261009T121314Z/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/wk-whole-kernel/20261009T121314Z/source-units/11650/idioms.bc", "-o", "/workspaces/repository/.build/wk-whole-kernel/20261009T121314Z/source-units/11650/assembly.bc"], "rc": 0}
- `v-wk-type-regressions-20261009/writer-regressions/twice.log`: {"call_parameters":0,"container_relations":0,"field_accesses":34,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":3,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":28,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-wk-type-regressions-20261009/writer-regressions/typed.log`: {"call_parameters":52,"container_relations":0,"field_accesses":35,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":3,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":28,"prototypes":0,"read_chain_loads":1,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-wk-type-regressions-20261009/writer-regressions.log`: AssertionError: hidden_pointer

The extract contains 12,604 observation/field/table rows from 34 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,127 regular files and read 253 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-wk-type-regressions-20261009/frozen-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-wk-type-regressions-20261009/frozen-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-wk-type-regressions-20261009/frozen-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-wk-type-regressions-20261009/frozen-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-wk-type-regressions-20261009.tar.gz.001.csv](v-wk-type-regressions-20261009.tar.gz.001.csv), [v-wk-type-regressions-20261009.tar.gz.002.csv](v-wk-type-regressions-20261009.tar.gz.002.csv), [v-wk-type-regressions-20261009.tar.gz.003.csv](v-wk-type-regressions-20261009.tar.gz.003.csv).
