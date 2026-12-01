# p-immediate-stores-20261012

Recorded 2026-10-10 from `results/p-immediate-stores-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p immediate stores 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-immediate-stores-20261012/family-guard-budget-failure/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #28 SMP PREEMPT Mon Oct 12 13:06:13 UTC 2026
- `p-immediate-stores-20261012/family-guard-budget-failure/native-kvm.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Mon Oct 12 14:43:54 UTC 2026
- `p-immediate-stores-20261012/family/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #28 SMP PREEMPT Mon Oct 12 13:06:13 UTC 2026

Observed results (source statements, including failed attempts):

- `p-immediate-stores-20261012/family-guard-budget-failure-controller.log`: if 'REP_RC=0' not in text:raise RuntimeError('eBPF load/execution failed')
- `p-immediate-stores-20261012/family-guard-budget-failure-controller.log`: RuntimeError: eBPF load/execution failed
- `p-immediate-stores-20261012/native-rebuild.log`: Kernel: arch/x86/boot/bzImage is ready  (#16)
- `p-immediate-stores-20261012/originals/after/13288/types.gz`: pointer_result_abi memchr
- `p-immediate-stores-20261012/originals/after/13288/types.gz`: {"call_parameters":1,"container_relations":0,"field_accesses":0,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"integer_pointer_values":0,"koperation_pointer_results":0,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":3,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `p-immediate-stores-20261012/originals/after/13288/idioms.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-after/sections.so", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-after/clamp.so", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-after/fences.so", "-passes=u-section-conventions,ebpfos-user-pointer-clamp,ebpfos-hardware-fences,verify", "/workspaces/repository/.build/p-immediate-stores-20261012/units/13288.bc", "-o", "/workspaces/repository/.build/p-immediate-stores-20261012/originals/after/13288/idioms.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 189 regular files and read 144 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-immediate-stores-20261012.001.csv](p-immediate-stores-20261012.001.csv).
