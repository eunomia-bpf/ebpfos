# v-callback-result-reads-20261009.tar.gz

Recorded 2026-10-10 from `results/v-callback-result-reads-20261009.tar.gz`. Run date 2026-10-09 (name); workstream V; stored allocation 7,352,320 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Callback-result raw: `results/v-callback-result-reads-20261009.tar.gz`
> (core compiler comparison, focused extraction/exclusion tests, separate native/eBPF
> KVM boots, baseline failure and tested binaries). Other compiler stages are frozen
> from WK `181325`; execution images are native #10 and eBPF #108. Core admission
> awaits WK; canonical IR/BTF/images are referenced only.

Recorded command/input/tool observations:

- `v-callback-result-reads-20261009/callback-committed-register-tests/callback_result-ir.log`: !5 = distinct !DICompileUnit(language: DW_LANG_C11, file: !6, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-callback-result-reads-20261009/callback-committed-register-tests/changed-prepared-ir.log`: !0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-callback-result-reads-20261009/callback-committed-register-tests/changed-prepared-ir.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-callback-result-reads-20261009/callback-baseline-kvm/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-callback-result-reads-20261009/callback-baseline-kvm/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -EACCES
- `v-callback-result-reads-20261009/callback-baseline-kvm/bpf-argument-types.log`: {"call_parameters":2,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":7,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-callback-result-reads-20261009.tar.gz:artifact-counts`: member_bytes=20003565
- `v-callback-result-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=7
- `v-callback-result-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3

The extract contains 1,337 observation/field/table rows from 20 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 132 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-callback-result-reads-20261009.tar.gz.001.csv](v-callback-result-reads-20261009.tar.gz.001.csv).
