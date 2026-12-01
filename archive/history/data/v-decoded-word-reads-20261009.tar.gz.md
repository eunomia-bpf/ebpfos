# v-decoded-word-reads-20261009.tar.gz

Recorded 2026-10-10 from `results/v-decoded-word-reads-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 16,265,216 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Decoded-word raw: `results/v-decoded-word-reads-20261009.tar.gz` (core compiler
> comparison, four regression compilations, focused checks, separate KVM logs,
> baseline rejection and initial diagnostics, tested sources/binaries). WK's
> `__remove_hrtimer` diagnostic retains the unproved loaded writable argument;
> this read rule supplies no write authority. Native image #10, eBPF image #108;
> canonical assets referenced only. Admission awaits WK; completed build removed.

Recorded command/input/tool observations:

- `v-type-next-20261009/host/baseline-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !20, splitDebugInlining: false, nameTableKind: None)
- `v-type-next-20261009/host/baseline-ir.log`: !32 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-type-next-20261009/host/source-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !20, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-type-next-20261009/kvm-corrected/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-type-next-20261009/kvm-corrected/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-type-next-20261009/regression-rcu_normal_store/types.log`: {"call_parameters":12,"container_relations":0,"field_accesses":12,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":1,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"unused_pointer_operands":2,"user_address_copies":0}
- `v-type-next-20261009/regression-rcu_normal_store/types.log`: pointer_result_abi _parse_integer_fixup_radix
- `v-type-next-20261009/kvm-corrected/bpf-argument-types.log`: {"call_parameters":3,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":13,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-decoded-word-reads-20261009.tar.gz:artifact-counts`: member_bytes=42664227
- `v-decoded-word-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=20
- `v-decoded-word-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=23

The extract contains 2,443 observation/field/table rows from 29 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 319 regular files and read 168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-decoded-word-reads-20261009.tar.gz.001.csv](v-decoded-word-reads-20261009.tar.gz.001.csv).
