# p-native-iret-callers-20261013

Recorded 2026-10-10 from `results/p-native-iret-callers-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-iret-callers-20261013.md](../../../experiments/p-asm-files/native-iret-callers-20261013.md):

> # Self-IRET native boundary and original callers
>
> Raw: `results/p-native-iret-callers-20261013/` (compressed).
> Counts, caller verdicts and BusyBox ranking, remaining declarations.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Existing exact inline-frame import of Linux's original `iret_to_self`; bulk-process all 188 declarations | `do_sync_core` in scoped KVM; seven originals newly compile. WK whole-image counts pending | No native-entry differential. Seven paired compiler checks, one registration boot and three original-caller loads; two stop at libbpf extern metadata |

Recorded command/input/tool observations:

- `p-native-iret-callers-20261013/registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-iret-callers-20261013/callers/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-iret-callers-20261013/postlink-selection.json.gz`: entries[15].status=failed
- `p-native-iret-callers-20261013/postlink-selection.json.gz`: entries[25].status=failed
- `p-native-iret-callers-20261013/after-2-types.log.gz`: {"call_parameters":0,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-iret-callers-20261013/after-3-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":0,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-iret-callers-20261013/registration.serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 248758 (timeout)
- `p-native-iret-callers-20261013/registration/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-iret-callers-20261013/callers/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-iret-callers-20261013/callers/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 212 regular files and read 174 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-iret-callers-20261013/WK084455-compilation-only.jsonl.gz: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [p-native-iret-callers-20261013.001.csv](p-native-iret-callers-20261013.001.csv).
