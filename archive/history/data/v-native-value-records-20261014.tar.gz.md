# v-native-value-records-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-value-records-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-VALUE-REGISTERS-20261014.md](../../../experiments/v-verifier/NATIVE-VALUE-REGISTERS-20261014.md):

> Key CSV. Raw: `results/v-native-value-records-20261014/`; final scoped receipts in `scope-preserved/kvm/2.tar.gz`, differential in `differential-preserved/`, frozen sources/commands in `checks.tar.gz`. Native registration: **1,549 IDs, return 0**. LLVM 18.1.3; 534 original native definitions unchanged across eight modules; 21 export controls / 8,192 host pairs and the existing packet/link suite pass. Pointer-bearing records, incomplete/misplaced fragments, special ABI shapes and conflicting contracts are refused. Verifier rules, budgets and per-CPU lowering are unchanged; no new KOperation or compiled body registered as native.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-value-records-20261014/image-build/linux-final-link.log.gz`: removed VAR 23699 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=338552 size=24 source_size=24 matches=0
- `v-native-value-records-20261014/image-build/linux-final-link.log.gz`: removed VAR 23701 __TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=338576 size=24 source_size=24 matches=0
- `v-native-value-records-20261014/differential/bpf-argument-types.log.gz`: {"call_parameters":4,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `v-native-value-records-20261014/differential/stock-verifier.log.gz`: processed 52 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `v-native-value-records-20261014/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=4 globals=4 instructions=53
- `v-native-value-records-20261014/image-build-structured/linux-final-link.log.gz`: removed VAR 24384 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549496 size=8 source_size=8 matches=0
- `v-native-value-records-20261014/image-build-structured/linux-final-link.log.gz`: kept 60603 types; removed 578 invalid allocation descriptions
- `v-native-value-records-20261014/image-build-structured/linux-zoffset-symbols.log.gz`: 00000000002d9a90 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 136 regular files and read 95 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-value-records-20261014.tar.gz.001.csv](v-native-value-records-20261014.tar.gz.001.csv).
