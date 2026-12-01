# p-immediate-stores-20261012.tar.gz

Recorded 2026-10-10 from `results/p-immediate-stores-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/immediate-stores-20261012.md](../../../experiments/p-asm-files/immediate-stores-20261012.md):

> Raw: `results/p-immediate-stores-20261012/`, retained compressed after
> publication as `results/p-immediate-stores-20261012.tar.gz`. No whole-image
> batch or canonical asset copy; native build reused in place. All guests
> bounded/owned and cleaned up.

Recorded command/input/tool observations:

- `p-immediate-stores-20261012/family/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #28 SMP PREEMPT Mon Oct 12 13:06:13 UTC 2026
- `p-immediate-stores-20261012/family/native-kvm.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Mon Oct 12 14:50:27 UTC 2026
- `p-immediate-stores-20261012/family/null-destination-8-kvm.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #28 SMP PREEMPT Mon Oct 12 13:06:13 UTC 2026

Observed results (source statements, including failed attempts):

- `p-immediate-stores-20261012/family/null-destination-8-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-immediate-stores-20261012/family/null-destination-8-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `p-immediate-stores-20261012/family/bpf-kvm.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-immediate-stores-20261012/family/bpf-kvm.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-immediate-stores-20261012/family/bpf-verifier.log`: processed 46500 insns (limit 1000000) max_states_per_insn 23 total_states 944 peak_states 265 mark_read 0
- `p-immediate-stores-20261012/originals/integrated/757/types.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-integrated/types.so", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-integrated/abi.so", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-integrated/arg-packets.so", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-integrated/subprograms.so", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-integrated/fences.so", "-load-pass-plugin=/workspaces/repository/.build/p-immediate-stores-20261012/tools-i
- `p-immediate-stores-20261012/originals/integrated/757/types.gz`: pointer_result_abi get_sigframe
- `p-immediate-stores-20261012/originals/integrated/757/types.gz`: {"call_parameters":2,"container_relations":0,"field_accesses":41,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":1,"integer_pointer_values":8,"koperation_pointer_results":1,"loop_pointer_values":0,"pointer_exchanges":0,"pointer_values":80,"prototypes":0,"read_chain_loads":0,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 261 regular files and read 194 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-immediate-stores-20261012.tar.gz.001.csv](p-immediate-stores-20261012.tar.gz.001.csv).
