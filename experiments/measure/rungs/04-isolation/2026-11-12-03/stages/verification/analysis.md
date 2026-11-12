# Kernel measurement

Path: build. Stage: verification.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-republish-20261112`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 29422 |
| compiled | 29422 |
| running_ebpf_from_boot | unknown |
| verified | 9531 |
| live_replaceable | unknown |
| native | 5 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 7881 | 71 | program of this type cannot use helper bpf_unspec#0 | unwind_next_frame; mp_irqdomain_free; print_PIC |
| pointer_provenance | 6996 | 153 | R1 invalid mem access 'scalar' | amd_nb_has_feature; hpet_cpuhp_dead; native_restore_boot_irq_mode |
| memory_bounds | 2405 | 938 | access beyond struct tracepoint_func at off 24 size 8 | __traceiter_reschedule_entry; __traceiter_vector_reserve_managed; find_isa_irq_apic |
| memory_write_authority | 535 | 19 | R1 cannot write into rdonly_untrusted_mem | apic_update_irq_cfg; __apic_intr_mode_select; its_select_mitigation |
| loop_bound | 410 | 87 | infinite loop detected at insn 10 | __acpi_acquire_global_lock; __xa_cmpxchg; sys_info_parse_param |
| offset_bounds | 401 | 189 | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | ioapic_mask_entry; __ioapic_write_entry; intel_find_matching_signature |
| verifier_limit | 262 | 2 | The sequence of 65537 jumps is too complex. | arch_populate_kprobe_blacklist; acpi_hw_validate_io_block; _find_first_and_and_bit |
| program_context | 222 | 36 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_getxattr; start_creating_user_path; __x64_sys_execveat |
| call_structure | 208 | 108 | recursive call from __nla_validate_parse() to __nla_validate_parse() | __fw_devlink_pickup_dangling_consumers; acpi_ut_copy_eobject_to_iobject; acpi_ex_do_debug_object |
| no_diagnostic | 208 | 1 | no terminating verifier diagnostic | kill_pid_usb_asyncio; xfpregs_get; __vring_new_virtqueue_packed |
| register_initialization | 142 | 7 | R3 !read_ok | dev_err_probe; do_change_type; btf_show |
| btf_metadata | 46 | 19 | struct ctl_table doesn't have field at offset 22 | acpi_ns_check_acpi_compliance; vp_notify_with_data; acpi_ns_detach_object |
| stack | 44 | 21 | invalid size of register spill | uart_get_iso7816_config; perf_event_ksymbol; acpi_tb_print_table_header |
| pointer_member_access | 41 | 35 | cannot access ptr member predicate_op with moff 16 in struct acpi_control_state with off 16 size 4 | acpi_ps_complete_op; acquire_reference_state; regex_match_full |
| btf_prototype | 37 | 19 | arg#0 expected pointer to stack or const struct bpf_dynptr | bpf_refcount_acquire_impl; bpf_list_push_front_impl; bpf_copy_from_user_str_dynptr |
| ownership | 34 | 1 | R1 must be referenced or trusted | bpf_task_work_ctx_reset; prb_read_valid; fpu_reset_from_exception_fixup |
| native_variadic_abi | 12 | 1 | The function __SCT__WARN_trap with variable args is unsupported. | bpf_prog_load; __sys_bpf; futex_lock_pi_atomic |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |

Recorded entries by tier: pipeline_bug 4 trusted 19748 verified 9670.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 4 | __x64_sys_timer_create; do_timer_create; early_init_intel |
| loading | export_errno_14 | 1 | futex_unlock_pi |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 19886 | BUG_func; IO_APIC_get_PCI_irq_vector; SEQ_printf |

Result: verified.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.
