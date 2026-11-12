# Refused definitions by verifier class, one row per trusted definition

Unit: the definition whose final body in this image is trusted (16576). Each appears
once, by the class of its own terminating verifier line, so the classes add up to
the trusted count. A definition that ends verified through another copy is not
counted here. Source: the export manifests' verifier records; no compiler,
verifier or guest ran for this table.

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 6393 | 69 | program of this type cannot use helper bpf_unspec#0 | unwind_next_frame; mp_irqdomain_free; print_PIC |
| pointer_provenance | 6327 | 158 | R1 invalid mem access 'scalar' | amd_nb_has_feature; hpet_cpuhp_dead; native_restore_boot_irq_mode |
| memory_bounds | 1708 | 904 | invalid access to memory, mem_size=1 off=1 size=1 | find_isa_irq_apic; strpbrk; x86_pci_root_bus_resources |
| memory_write_authority | 484 | 19 | R1 cannot write into rdonly_untrusted_mem | apic_update_irq_cfg; its_select_mitigation; setup_xstate_cache |
| offset_bounds | 357 | 164 | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | ioapic_mask_entry; intel_find_matching_signature; cpu_show_gds |
| loop_bound | 341 | 81 | infinite loop detected at insn 10 | sys_info_parse_param; serial_putc; hvc_alloc |
| call_structure | 226 | 85 | recursive call from __nla_validate_parse() to __nla_validate_parse() | acpi_ut_copy_eobject_to_iobject; put_ctx; btf_native_scalar_storage |
| verifier_limit | 220 | 2 | The sequence of 65537 jumps is too complex. | arch_populate_kprobe_blacklist; acpi_hw_validate_io_block; d_ancestor |
| program_context | 121 | 19 | program must be sleepable to call sleepable kfunc _copy_from_user | start_creating_user_path; do_utimes; user_path_at |
| register_initialization | 95 | 7 | R3 !read_ok | dev_err_probe; do_change_type; btf_show |
| scalar_argument | 52 | 4 | R1 is not a scalar | rcu_check_gp_kthread_expired_fqs_timer; intel_arch_events_quirk; submit_bio_noacct |
| no_diagnostic | 52 | 1 | no terminating verifier diagnostic | kill_pid_usb_asyncio; xfpregs_get; xstateregs_get |
| btf_prototype | 41 | 18 | arg#0 expected pointer to stack or const struct bpf_dynptr | bpf_refcount_acquire_impl; bpf_list_push_front_impl; bpf_copy_from_user_str_dynptr |
| stack | 36 | 17 | invalid size of register spill | uart_get_iso7816_config; perf_event_ksymbol; acpi_tb_print_table_header |
| pointer_member_access | 34 | 28 | cannot access ptr member predicate_op with moff 16 in struct acpi_control_state with off 16 size 4 | acpi_ps_complete_op; acquire_reference_state; acpi_ut_copy_iobject_to_iobject |
| btf_metadata | 34 | 17 | struct ctl_table doesn't have field at offset 22 | acpi_ns_check_acpi_compliance; vp_notify_with_data; acpi_ns_detach_object |
| ownership | 32 | 1 | R1 must be referenced or trusted | bpf_task_work_ctx_reset; prb_read_valid; fpu_reset_from_exception_fixup |
| native_variadic_abi | 23 | 1 | The function __SCT__WARN_trap with variable args is unsupported. | futex_lock_pi_atomic; put_task_struct.7832; ip_mc_msfget |

Exported entries by tier: trusted 30164 verified 10197.
