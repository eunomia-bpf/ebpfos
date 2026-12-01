# p-native-multi-forward-20261015

Recorded 2026-10-10 from `results/p-native-multi-forward-20261015`. Run date 2026-10-15 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p native multi forward 20261015. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-native-multi-forward-20261015/registration-and-source-family/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-multi-forward-20261015/image/linux-final-link.log.gz`: removed VAR 25559 __TRACE_SYSTEM____GFP_RETRY_MAYFAIL_BIT .init.data offset=344760 size=24 source_size=24 matches=0
- `p-native-multi-forward-20261015/image/linux-final-link.log.gz`: removed VAR 25561 __TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=344784 size=24 source_size=24 matches=0
- `p-native-multi-forward-20261015/before-4-import.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/types.so", "-passes=ebpfos-native-set,verify", "/tmp/p-native-multi-forward-20261015/before/4.bc", "-o", "/tmp/p-native-multi-forward-20261015/before/4/native.bc"], "rc": 0, "function": "trace_raw_output_sched_stat_runtime"}
- `p-native-multi-forward-20261015/after-2-import.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/types.so", "-passes=ebpfos-native-set,verify", "/tmp/p-native-multi-forward-20261015/after/2.bc", "-o", "/tmp/p-native-multi-forward-20261015/after/2/native.bc"], "rc": 0, "function": "trace_raw_output_sched_process_template"}
- `p-native-multi-forward-20261015/after-10-import.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/types.so", "-passes=ebpfos-native-set,verify", "/tmp/p-native-multi-forward-20261015/after/10.bc", "-o", "/tmp/p-native-multi-forward-20261015/after/10/native.bc"], "rc": 0, "function": "trace_raw_output_sched_pi_setprio"}
- `p-native-multi-forward-20261015/after-10-lower/types.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/types.so", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/abi.so", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/arg-packets.so", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/subprograms.so", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/fences.so", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/wide-integers.so", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/null-checks.so",
- `p-native-multi-forward-20261015/after-10-lower/types.json.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":8,"fixed_memory_equalities":0,"forward_enums":0,"forwarded_trusted_arguments":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"initializer_witnesses":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_identities":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":15,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_poi
- `p-native-multi-forward-20261015/after-10-lower/memory-lowering.json.gz`: {"argv": ["opt-18", "-load-pass-plugin=/tmp/p-native-multi-forward-20261015/borrowed-compiler/assembly.so", "-passes=p-x86-memory-lower", "/tmp/p-native-multi-forward-20261015/after/10/optimize.bc", "-o", "/tmp/p-native-multi-forward-20261015/after/10/memory-lowering.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 319 regular files and read 313 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-multi-forward-20261015/before-4-import.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-multi-forward-20261015/after-2-import.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-multi-forward-20261015/after-4-inventory.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-multi-forward-20261015/after-10-import.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-multi-forward-20261015/after-units.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-multi-forward-20261015/after-18-import.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-multi-forward-20261015/after-2-inventory.json.gz: JSON parsing failed; preserved diagnostic lines only
- p-native-multi-forward-20261015/before-1-inventory.json.gz: JSON parsing failed; preserved diagnostic lines only

240 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-native-multi-forward-20261015.001.csv](p-native-multi-forward-20261015.001.csv).
