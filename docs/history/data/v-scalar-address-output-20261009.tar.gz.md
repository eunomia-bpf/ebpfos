# v-scalar-address-output-20261009.tar.gz

Recorded 2026-10-10 from `results/v-scalar-address-output-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 22,495,232 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Scalar-address-output raw: `results/v-scalar-address-output-20261009.tar.gz`
> (whole-image compiler comparisons, map compiler outputs, WK rows, focused
> exclusions, separate KVM boots, initial diagnostics, exact sources/binaries).
> Type/argument source base `fa93af72` plus this rule; other stages frozen from
> WK `181325`, execution image #108. Kernel admission and earlier regression
> recovery await WK; canonical files referenced only.

Recorded command/input/tool observations:

- `v-scalar-address-output-20261009/focused-final/baseline-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !8, splitDebugInlining: false, nameTableKind: None)
- `v-scalar-address-output-20261009/focused-final/baseline-ir.log`: !23 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-scalar-address-output-20261009/focused-final/source-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !2, retainedTypes: !8, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-scalar-address-output-20261009/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-scalar-address-output-20261009/differential/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-scalar-address-output-20261009/prepared-differential/bpf-argument-types.log`: {"call_parameters":22,"container_relations":0,"field_accesses":5,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":6,"prototypes":0,"read_chain_loads":6,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-scalar-address-output-20261009/prepared-differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=22 instructions=163
- `v-scalar-address-output-20261009/prepared-differential/stock-verifier.log`: processed 267 insns (limit 1000000) max_states_per_insn 1 total_states 14 peak_states 14 mark_read 0
- `v-scalar-address-output-20261009/final-differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=22 instructions=163
- `v-scalar-address-output-20261009/final-differential/stock-verifier.log`: processed 267 insns (limit 1000000) max_states_per_insn 1 total_states 14 peak_states 14 mark_read 0
- `v-scalar-address-output-20261009/focused-run.log`: AssertionError: ('repaired', 'full', 'define dso_local i64 @full(ptr noundef %0, ptr nocapture noundef writeonly %1) local_unnamed_addr #0 !dbg !26 {\n  tail call void @llvm.dbg.value(metadata ptr %0, metadata !36, metadata !DIExpression()), !dbg !38\n  tail call void @llvm.dbg.value(metadata ptr %1, metadata !37, metadata !DIExpression()), !dbg !38\n  %3 = getelementptr inbounds %struct.input, ptr %0, i64 0, i32 1, !dbg !39\n  %4 = ptrtoint ptr %3 to i64, !dbg !40\n  store i64 %4, ptr %1, align 8, !dbg !41, !tbaa !42\n  %5 = call i64 @__ebpfos_read_64_a8(ptr %3), !dbg !46\n  ret i64 %5, !dbg !47\n}')

The extract contains 22,836 observation/field/table rows from 56 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,766 regular files and read 309 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-scalar-address-output-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/baseline-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/baseline-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-address-output-20261009/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-scalar-address-output-20261009.tar.gz.001.csv](v-scalar-address-output-20261009.tar.gz.001.csv), [v-scalar-address-output-20261009.tar.gz.002.csv](v-scalar-address-output-20261009.tar.gz.002.csv), [v-scalar-address-output-20261009.tar.gz.003.csv](v-scalar-address-output-20261009.tar.gz.003.csv), [v-scalar-address-output-20261009.tar.gz.004.csv](v-scalar-address-output-20261009.tar.gz.004.csv), [v-scalar-address-output-20261009.tar.gz.005.csv](v-scalar-address-output-20261009.tar.gz.005.csv).
