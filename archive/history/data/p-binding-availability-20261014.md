# p-binding-availability-20261014

Recorded 2026-10-10 from `results/p-binding-availability-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [experiments/p-asm-files/binding-availability-20261014.md](../../../experiments/p-asm-files/binding-availability-20261014.md).

Recorded command/input/tool observations:

- `p-binding-availability-20261014/callers/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-binding-availability-20261014/compiled-authority-callers/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-binding-availability-20261014/baseline-build.log.gz`: clang++-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `p-binding-availability-20261014/build.log.gz`: /tmp/p-binding-availability-20261014/source/tools/componentizer/btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-binding-availability-20261014/after-21-types.log.gz`: {"call_parameters":2,"container_argument_contracts":0,"container_relations":0,"field_accesses":31,"fixed_memory_equalities":0,"forward_enums":1,"global_storage_roots":0,"import_prototypes":1,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":3,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":2,"pointer_exchanges":0,"pointer_values":29,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-binding-availability-20261014/callers.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1103657 (timeout)
- `p-binding-availability-20261014/after-3-types.log.gz`: {"call_parameters":2,"container_argument_contracts":0,"container_relations":0,"field_accesses":3,"fixed_memory_equalities":0,"forward_enums":1,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":0,"koperation_pointer_results":1,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":1,"pointer_exchanges":0,"pointer_values":3,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":1,"user_address_copies":0}
- `p-binding-availability-20261014/callers/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-binding-availability-20261014/compiled-authority-callers/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-binding-availability-20261014/compiled-authority-callers/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 333 regular files and read 236 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-binding-availability-20261014.001.csv](p-binding-availability-20261014.001.csv).
