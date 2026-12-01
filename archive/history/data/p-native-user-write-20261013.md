# p-native-user-write-20261013

Recorded 2026-10-10 from `results/p-native-user-write-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-user-write-20261013.md](../../../experiments/p-asm-files/native-user-write-20261013.md):

> # Checked user-store callers, 2026-10-13
>
> Raw: `results/p-native-user-write-20261013/`; key CSV, 57 failed declarations.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Checked `put_user` macro/register ABI; source stack identity | 0 measured; `bpf_task_fd_query_copy`, `__x64_sys_sendfile` newly compile | None for unchanged native entries; 30 caller controls and 9 read-regression controls pass |
> | Bulk BTF registration | 135 native entries from all 192 declarations; 57 failures | One bounded KVM registration boot, rc 0; no entry execution |

Recorded command/input/tool observations:

- `p-native-user-write-20261013/initial-after-10-codegen.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/p-native-user-write-20261013/after/10/assembly-requirements.bc -o /tmp/p-native-user-write-20261013/after/10/program.o
- `p-native-user-write-20261013/initial-after-11-codegen.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/p-native-user-write-20261013/after/11/assembly-requirements.bc -o /tmp/p-native-user-write-20261013/after/11/program.o
- `p-native-user-write-20261013/registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-user-write-20261013/stack-fix-before-2-assembly-requirements.log.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in do_arch_prctl_64
- `p-native-user-write-20261013/initial-after-5-assembly-requirements.log.gz`: error: unlowered x86 assembly: opcode=CALL64pcrel32; C call requires side effects and a proved clear direction flag in arch_tlbbatch_flush at line 2157404079
- `p-native-user-write-20261013/stack-fix-before-8-types.log.gz`: {"call_parameters":1,"container_argument_contracts":0,"container_relations":0,"field_accesses":6,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":3,"indexed_object_arguments":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":8,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-native-user-write-20261013/stack-fix-before-8-types.log.gz`: pointer_result_abi find_task_by_vpid
- `p-native-user-write-20261013/stack-fix-after-2-assembly-requirements.log.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in do_arch_prctl_64
- `p-native-user-write-20261013/registration/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-user-write-20261013/registration/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 685 regular files and read 662 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-user-write-20261013.001.csv](p-native-user-write-20261013.001.csv).
