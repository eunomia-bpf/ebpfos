# p-native-null-compose-20261017

Recorded 2026-10-10 from `results/p-native-null-compose-20261017`. Run date 2026-10-17 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native null compose 20261017. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-null-compose-20261017/first-stage/null-scoped/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-null-compose-20261017/read-facts-refused/null-scoped/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-null-compose-20261017/image-existing-output.log.gz`: FileExistsError: [Errno 17] File exists: '/workspaces/repository/.build/p-native-binding-bulk-20261014/string-contracts/image-null-compose'
- `p-native-null-compose-20261017/objtool.log.gz`: /tmp/p-native-null-compose-20261017/vmlinux.o: warning: objtool: .eh_frame+0x4b44: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `p-native-null-compose-20261017/sc-before-4302-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-null-compose-20261017/new-types.so", "-passes=ebpfos-native-reconcile,ebpfos-btf-types,verify", "/tmp/p-native-null-compose-20261017/units/4302.bc", "-o", "/tmp/p-native-null-compose-20261017/before/4302.bc"], "rc": 0}
- `p-native-null-compose-20261017/sc-before-4302-types.log.gz`: {"bound_object_consumers":0,"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":2,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"initializer_witnesses":18,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":1,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_objec
- `p-native-null-compose-20261017/read-facts-refused/null-scoped/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-null-compose-20261017/read-facts-refused/null-scoped/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-null-compose-20261017/image/linux-zoffset-symbols.log.gz`: 0000000000342080 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 265 regular files and read 221 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-null-compose-20261017.001.csv](p-native-null-compose-20261017.001.csv).
