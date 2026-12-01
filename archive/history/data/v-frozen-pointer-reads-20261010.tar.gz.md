# v-frozen-pointer-reads-20261010.tar.gz

Recorded 2026-10-10 from `results/v-frozen-pointer-reads-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 11,603,968 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Frozen-read raw: `results/v-frozen-pointer-reads-20261010.tar.gz` (focused core
> lowering, four regression drivers, exclusions, exact compiler snapshots/binaries,
> separate KVM comparison and baseline rejection). Compiler base `7a964c94`; other
> stages frozen from WK `212020`. WK admission counts remain pending.

Recorded command/input/tool observations:

- `v-frozen-read-20261010/host-verified/baseline-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)
- `v-frozen-read-20261010/host-verified/baseline-ir.log`: !24 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-frozen-read-20261010/host-verified/repaired-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !2, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-frozen-read-20261010/kvm-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-frozen-read-20261010/kvm-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-frozen-read-20261010/compiler/wk-identity.json.gz`: compiler.loop-counts.so=87d2925b66827b7f2bae5f3d089c838d95b340268aa3b6ecad0076d60f54c0cb
- `v-frozen-read-20261010/core-baseline/types.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-frozen-read-20261010/core-baseline/types.log`: pointer_result_abi perf_event_groups_first
- `v-frozen-pointer-reads-20261010.tar.gz:artifact-counts`: member_bytes=28270880
- `v-frozen-pointer-reads-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=24
- `v-frozen-pointer-reads-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 157 regular files and read 70 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-frozen-pointer-reads-20261010.tar.gz.001.csv](v-frozen-pointer-reads-20261010.tar.gz.001.csv).
