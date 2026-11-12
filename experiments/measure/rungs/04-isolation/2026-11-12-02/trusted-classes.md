# Refused definitions by final verifier diagnostic

The measured isolation image has **19,746 trusted definitions**; each appears
once below, by the terminating line of its normal-verifier rejection. The
first page `aot-boot.csv` and every numbered page supply the definition set.
The earlier 16,576 total omitted the first page's 3,170 trusted definitions.

Job 486 read the retained multiline load logs on independent worker processes
in 44 seconds. Causes agree with the export summaries for 19,417 definitions
and differ for 329. This is diagnostic re-extraction over the measured image,
with no compilation or new verification. Raw table:
`/workspaces/store/trees/edit-loop-native/raw/trusted-classes-20261112T071242Z.csv`.

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 7875 | 71 | program of this type cannot use helper bpf_unspec#0 | unwind_next_frame; mp_irqdomain_free; print_PIC |
| pointer_provenance | 6996 | 153 | R1 invalid mem access 'scalar' | amd_nb_has_feature; hpet_cpuhp_dead; native_restore_boot_irq_mode |
| memory_bounds | 2405 | 938 | access beyond struct tracepoint_func at off 24 size 8 | __traceiter_reschedule_entry; __traceiter_vector_reserve_managed; find_isa_irq_apic |
| memory_write_authority | 535 | 19 | R1 cannot write into rdonly_untrusted_mem | apic_update_irq_cfg; __apic_intr_mode_select; its_select_mitigation |
| loop_bound | 410 | 87 | infinite loop detected at insn 10 | __acpi_acquire_global_lock; __xa_cmpxchg; sys_info_parse_param |
| offset_bounds | 401 | 189 | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | ioapic_mask_entry; __ioapic_write_entry; intel_find_matching_signature |
| verifier_limit | 267 | 2 | The sequence of 65537 jumps is too complex. | arch_populate_kprobe_blacklist; acpi_hw_validate_io_block; _find_first_and_and_bit |
| program_context | 222 | 36 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_getxattr; start_creating_user_path; __x64_sys_execveat |
| call_structure | 208 | 108 | recursive call from __nla_validate_parse() to __nla_validate_parse() | __fw_devlink_pickup_dangling_consumers; acpi_ut_copy_eobject_to_iobject; acpi_ex_do_debug_object |
| register_initialization | 142 | 7 | R3 !read_ok | dev_err_probe; do_change_type; btf_show |
| no_diagnostic | 69 | 1 | no terminating verifier diagnostic | kill_pid_usb_asyncio; xfpregs_get; __vring_new_virtqueue_packed |
| btf_metadata | 46 | 19 | struct ctl_table doesn't have field at offset 22 | acpi_ns_check_acpi_compliance; vp_notify_with_data; acpi_ns_detach_object |
| stack | 44 | 21 | invalid size of register spill | uart_get_iso7816_config; perf_event_ksymbol; acpi_tb_print_table_header |
| pointer_member_access | 41 | 35 | cannot access ptr member predicate_op with moff 16 in struct acpi_control_state with off 16 size 4 | acpi_ps_complete_op; acquire_reference_state; regex_match_full |
| btf_prototype | 37 | 19 | arg#0 expected pointer to stack or const struct bpf_dynptr | bpf_refcount_acquire_impl; bpf_list_push_front_impl; bpf_copy_from_user_str_dynptr |
| ownership | 34 | 1 | R1 must be referenced or trusted | bpf_task_work_ctx_reset; prb_read_valid; fpu_reset_from_exception_fixup |
| native_variadic_abi | 12 | 1 | The function __SCT__WARN_trap with variable args is unsupported. | bpf_prog_load; __sys_bpf; futex_lock_pi_atomic |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |

Recorded normal load attempts: verified 9,671, trusted 19,747, pipeline failure 4.
One trusted entry's definition has a different final placement; entry attempts
and the 19,746 trusted definitions have distinct units.
