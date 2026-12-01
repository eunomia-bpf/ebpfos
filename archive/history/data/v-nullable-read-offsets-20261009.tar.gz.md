# v-nullable-read-offsets-20261009.tar.gz

Recorded 2026-10-10 from `results/v-nullable-read-offsets-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 13,570,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Nullable-read-offset raw: `results/v-nullable-read-offsets-20261009.tar.gz`
> (core compiler comparison, four regression compilations, focused exclusions and
> unchanged non-null interfaces, separate native/eBPF KVM logs, initial non-BPF
> input diagnostic, commands and tested binaries). Other stages frozen from WK
> `212020`; type binary from the reader-register repair. Native image #10, eBPF
> image #108. Core admission awaits WK. Canonical assets referenced only; completed
> workstream build removed.

Recorded command/input/tool observations:

- `v-type-current-20261009/focused-tests/callback_result-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-type-current-20261009/focused-tests/changed-prepared-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-type-current-20261009/focused-tests/changed-prepared-ir.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-type-current-20261009/repaired-kvm/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-type-current-20261009/repaired-kvm/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-type-current-20261009/control-baseline-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-type-current-20261009/repaired-kvm/bpf-argument-types.log`: {"call_parameters":2,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-nullable-read-offsets-20261009.tar.gz:artifact-counts`: member_bytes=39702997
- `v-nullable-read-offsets-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=16
- `v-nullable-read-offsets-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=27

The extract contains 1,915 observation/field/table rows from 25 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 231 regular files and read 112 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-nullable-read-offsets-20261009.tar.gz.001.csv](v-nullable-read-offsets-20261009.tar.gz.001.csv).
