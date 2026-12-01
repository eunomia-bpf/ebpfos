# v-native-linked-contracts-20261014.tar.gz

Recorded 2026-10-10 from `results/v-native-linked-contracts-20261014.tar.gz`. Run date 2026-10-14 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/NATIVE-LINKED-CONTRACTS-20261014.md](../../../experiments/v-verifier/NATIVE-LINKED-CONTRACTS-20261014.md):

> Raw: `results/v-native-linked-contracts-20261014/`. The paired comparison selects 69 prior and 69 new KVM receipts; an additional identical-object 69-load arm remains recorded. Image `fd75117ab8d1`, checker `215e4ffe8`, four CPUs/4 GiB, field permissions and budgets stay fixed. No full-image preparation/run, native export, verifier, per-CPU lowering or KOperation change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-native-linked-contracts-20261014/verdicts.json.gz`: [0].checks[0].failed=woken_wake_function
- `v-native-linked-contracts-20261014/verdicts.json.gz`: [0].checks[1].failed=woken_wake_function
- `v-native-linked-contracts-20261014/differential/native-nonnull-bpf-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2417840 (timeout)
- `v-native-linked-contracts-20261014/summary.json.gz`: artifacts.source-candidate/tools/componentizer/btf_type_pass.cpp=6cbfa074f0a8de49695304329b1dce8a7828d2ad284373316d866c240f115a5c
- `v-native-linked-contracts-20261014/ordered-control.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":1,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_addr
- `v-native-linked-contracts-20261014/order-regression-before.log.gz`: AssertionError: ('late_write_conditional', {('try_contextual_consume', 'bpf_kfunc', -1), ('late_write_conditional', 'arg:nonnull', 0), ('nullable_inner', 'arg:trusted', 0), ('scalar_closed', 'arg:untrusted', 0), ('source_closed', 'arg:trusted', 0), ('shifted_member', 'arg:trusted', 0), ('inner', 'arg:trusted', 0), ('displaced_member', 'arg:trusted', 0), ('nonnull_nullable', 'arg:trusted', 0), ('guarded_member_write', 'arg:trusted', 0), ('user_void_input', 'bpf_kfunc', -1), ('nonnull_reload', 'arg:nonnull', 0), ('flag_only', 'arg:untrusted', 0), ('explicit', 'arg:untrusted', 0), ('scalar_guarded_caller', 'arg:untrusted', 0), ('contex

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 244 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-native-linked-contracts-20261014.tar.gz.001.csv](v-native-linked-contracts-20261014.tar.gz.001.csv), [v-native-linked-contracts-20261014.tar.gz.002.csv](v-native-linked-contracts-20261014.tar.gz.002.csv), [v-native-linked-contracts-20261014.tar.gz.003.csv](v-native-linked-contracts-20261014.tar.gz.003.csv), [v-native-linked-contracts-20261014.tar.gz.004.csv](v-native-linked-contracts-20261014.tar.gz.004.csv), [v-native-linked-contracts-20261014.tar.gz.005.csv](v-native-linked-contracts-20261014.tar.gz.005.csv), [v-native-linked-contracts-20261014.tar.gz.006.csv](v-native-linked-contracts-20261014.tar.gz.006.csv), [v-native-linked-contracts-20261014.tar.gz.007.csv](v-native-linked-contracts-20261014.tar.gz.007.csv).
