# Assembly control-transfer dependency census

Original LLVM18.1.3 linked IR: `20261006-2d3e88d9f`; raw `results/m2-assembly-dependencies-20261007.tar.gz`.

**2150 inline sites in 1515 functions expose 11 named control-transfer dependencies.** These are additional static obligations, not admitted calls or exact dynamic closures.

The read-only C++ tool parses assembly with LLVM MC and records instructions whose descriptors identify calls or branches. Named single-symbol expressions are retained, including alternative sections and PLT variants. Register/memory/immediate/arithmetic targets remain unresolved; labels local to the parsed block and temporary symbols do not add function edges. Module assembly is measured separately without assigning it a source caller. Embedded data is recorded, not disassembled; encoded instructions or directive-driven calls may remain hidden.

LLVM operand templates are deliberately unexpanded: no fake register, CPU state, service binding or source substitution is introduced. The unexpanded_template flag conservatively marks any dollar-containing template, including escaped literal dollars; it does not count proven operand substitutions. A syntactically accepted raw template is not complete decoding. Literal targets observed while parsing a partial/unexpanded block are retained as possible dependencies with those flags. All original assembly obligations stay open; MC parsing does not prove source contexts, semantics, native instruction lifting, KOperations or stock admission. The headline and conditional idiom coverage retain their original conservative graph; the milestone supplement expands dependencies without granting coverage.

| Measurement | Sites |
| --- | ---: |
| Original inline assembly | 32837 |
| MC parser did not finish | 16745 |
| Dollar-containing template (potential operands) | 21887 |
| Embedded data emissions | 8331 |
| call instruction | 2170 |
| conditional_branch instruction | 11 |
| unconditional_branch instruction | 573 |

## Named dependency hubs

Caller counts overlap; handling one target does not admit any caller. Body status refers only to the original IR, never the replaced ELF. Full per-site opcodes/expressions/flags and every caller are in raw JSON.

| Target | Original body | Distinct callers | Examples |
| --- | --- | ---: | --- |
| `preempt_schedule_thunk` | no_ir_symbol | 812 | ___d_drop, ___perf_sw_event, __apply_to_page_range, __bpf_get_stack, __bpf_local_storage_insert_cache, __bpf_prog_enter_sleepable |
| `preempt_schedule_notrace_thunk` | no_ir_symbol | 462 | __bpf_trace_sys_enter, __bpf_trace_sys_exit, __ftrace_trace_stack, __perf_sw_event, __set_cyc2ns_scale, __trace_array_puts |
| `rep_movs_alternative` | no_ir_symbol | 156 | __htab_map_lookup_and_delete_batch, __x64_sys_adjtimex, __x64_sys_capget, __x64_sys_copy_file_range, __x64_sys_fcntl, __x64_sys_file_getattr |
| `__sw_hweight64` | no_ir_symbol | 72 | __bitmap_weight, __bitmap_weight_and, __bitmap_weight_andnot, __bitmap_weighted_or, __bitmap_weighted_xor, __dl_server_attach_root |
| `irq_enter_rcu` | ir_body | 20 | common_interrupt, fred_sysvec_apic_timer_interrupt, fred_sysvec_call_function, fred_sysvec_call_function_single, fred_sysvec_error_interrupt, fred_sysvec_irq_work |
| `irq_exit_rcu` | ir_body | 20 | common_interrupt, fred_sysvec_apic_timer_interrupt, fred_sysvec_call_function, fred_sysvec_call_function_single, fred_sysvec_error_interrupt, fred_sysvec_irq_work |
| `__sw_hweight32` | no_ir_symbol | 10 | __x64_sys_listns, __x64_sys_pidfd_send_signal, freeze_inc, freeze_super, memweight, setup_arch_pebs_sample_data |
| `rep_stos_alternative` | no_ir_symbol | 9 | __x64_sys_file_getattr, __x64_sys_sched_getattr, bpf_ebpfos_effect_clear_user, copy_fpstate_to_sigframe, copy_siginfo_to_user, elf_load |
| `__clear_pages_unrolled` | no_ir_symbol | 6 | alloc_low_pages, clear_page, dup_task_struct, handle_mm_fault, kernel_init_pages, shmem_get_folio_gfp |
| `write_ibpb` | declaration_only | 6 | arch_exit_to_user_mode_prepare, arch_exit_to_user_mode_prepare.6674, arch_exit_to_user_mode_prepare.842, arch_prctl_spec_ctrl_set, ret_from_fork, switch_mm_irqs_off |
| `__alt_reloc_selftest` | ir_body | 1 | alt_reloc_selftest |

## Module assembly

Its transfer records and parser/data flags are retained in the raw report. They are not attributed to individual IR entries or omitted from a claimed complete decoded closure. No new KVM or switching result is claimed.
