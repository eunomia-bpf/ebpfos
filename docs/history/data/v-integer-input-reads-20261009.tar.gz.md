# v-integer-input-reads-20261009.tar.gz

Recorded 2026-10-10 from `results/v-integer-input-reads-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 14,835,712 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Integer-input raw: `results/v-integer-input-reads-20261009.tar.gz`
> (`whole-changed-readers.json`, whole-image LLVM logs, `core-interfaces.json`,
> `regression-final/`, separate KVM boots/verifier logs, compiler snapshots and
> recipes). Actual source types exclude transported pointer words and annotated
> inputs. Literal-address `apic_mem_wait_icr_idle` and output-buffer rejection
> `ip6_compressed_string` remain unchanged. Core execution and WK delta are
> unmeasured; no separate whole-image load loop ran.

Recorded command/input/tool observations:

- `v-integer-input-reads-20261009/chains-final/linked-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !40, splitDebugInlining: false, nameTableKind: None)
- `v-integer-input-reads-20261009/chains-final/linked-ir.log`: !80 = distinct !DICompileUnit(language: DW_LANG_C11, file: !81, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `v-integer-input-reads-20261009/chains-final/linked-ir.log`: !83 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `v-integer-input-reads-20261009/differential-before.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-integer-input-reads-20261009/differential-before/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-integer-input-reads-20261009/preliminary-after-v_read_integer_ordered-type.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":2,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-integer-input-reads-20261009/pre-source-guard-differential-after.log`: {"entry": "v_read_integer_word", "paired_cases": 4096, "differences": 0, "distinct_results": 8}
- `v-integer-input-reads-20261009/after-v_read_integer_word-type.log`: {"call_parameters":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":2,"same_object_pointer_differences":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-integer-input-reads-20261009.tar.gz:artifact-counts`: member_bytes=43631106
- `v-integer-input-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=24
- `v-integer-input-reads-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=28

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,220 regular files and read 316 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-integer-input-reads-20261009/compiler-source-after/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-integer-input-reads-20261009/compiler-source-after/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-integer-input-reads-20261009.tar.gz.001.csv](v-integer-input-reads-20261009.tar.gz.001.csv), [v-integer-input-reads-20261009.tar.gz.002.csv](v-integer-input-reads-20261009.tar.gz.002.csv), [v-integer-input-reads-20261009.tar.gz.003.csv](v-integer-input-reads-20261009.tar.gz.003.csv), [v-integer-input-reads-20261009.tar.gz.004.csv](v-integer-input-reads-20261009.tar.gz.004.csv).
