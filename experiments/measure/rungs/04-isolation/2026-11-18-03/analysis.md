# Kernel measurement

Path: build. Stage: verification.

Scope: Retained normal BPF_PROG_LOAD results; accepted definitions only. Failed/incomplete loads retain unknown execution/native status; no boot or live claim.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-verification-20261118T080852Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31693 |
| compiled | 31693 |
| running_ebpf_from_boot | unknown |
| verified | 20463 |
| live_replaceable | unknown |
| native | unknown |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 3814 | 140 | R0 invalid mem access 'ptr_or_null_' | sg_free_table; copy_page_to_iter_nofault; blake2s_update |
| memory_bounds | 1991 | 816 | invalid access to memory, mem_size=1 off=1 size=1 | part_inflight_show; part_uevent; match_token |
| other | 1407 | 93 | program of this type cannot use helper bpf_unspec#0 | __bitmap_weighted_or; __initstub__kmod_aperfmperf__213_546_bp_init_aperfmperfearly; __find_nth_bit |
| offset_bounds | 1003 | 341 | value -17179869184 makes rdonly_mem pointer be out of bounds | prev_badblocks; pci_reset_function_locked; pci_load_saved_state |
| program_context | 320 | 46 | program must be sleepable to call sleepable kfunc _copy_from_user | kstrtouint_from_user; uart_set_rs485_config; copy_clone_args_from_user |
| call_structure | 214 | 116 | recursive call from __nla_validate_parse() to __nla_validate_parse() | acpi_expose_nondev_subnodes; emit_bpf_dispatcher; parse_probe_arg |
| ownership | 78 | 2 | R1 must be referenced or trusted | devkmsg_llseek; copy_creds; tick_check_new_device |
| stack | 73 | 31 | invalid size of register spill | console_setup; print_worker_info; mapping_try_invalidate |
| btf_prototype | 63 | 19 | arg#0 has unsupported set of tags | ioapic_configure_entry; try_enable_preferred_console; adjust_scalar_min_max_vals |
| pointer_member_access | 52 | 21 | cannot access ptr member name with moff 0 in struct aa_policy with off 0 size 4 | setup_mnt; dup_mmap; uart_startup |
| memory_alignment | 39 | 6 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | irq_matrix_assign_system; perf_ibs_stop; irq_matrix_assign |
| loop_bound | 17 | 17 | infinite loop detected at insn 1093 | __initstub__kmod_amd_bus__343_412_amd_postcore_init2; show_all_workqueues; setup_boot_kprobe_events |
| register_initialization | 8 | 4 | R3 !read_ok | percpu_modalloc; hash_cands; module_section_image_alloc |
| scalar_argument | 4 | 1 | R2 is not a scalar | __apply_microcode_amd; pt_config_buffer; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function next_tgid() return value not void or scalar. Only those are supported. | next_tgid; format_decode |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |

Recorded entries by tier: trusted 9086 unknown 2144 verified 20463.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | R0 invalid mem access 'ptr_or_null_' | 670 | __audit_syscall_entry; __bpf_prog_enter_sleepable; __bpf_prog_enter_sleepable_recur |
| loading | program of this type cannot use helper bpf_unspec#0 | 436 | ____sys_recvmsg; __arch_hweight32; __arch_hweight64 |
| loading | R6 invalid mem access 'scalar' | 435 | __bpf_prog_get; __bts_event_start; __change_pid |
| loading | R1 invalid mem access 'scalar' | 344 | __attach_to_pi_owner; __bpf_prog_select_runtime; __bpf_prog_test_run_raw_tp |
| loading | R1 invalid mem access 'untrusted_ptr_or_null_' | 248 | __audit_filter_op; __bpf_async_init; __bpf_free_used_maps |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs untrusted_ptr_) | 232 | __anon_vma_prepare; __btf_resolve_size; __dev_get_by_index |
| loading | invalid access to memory, mem_size=1 off=1 size=1 | 217 | __acpi_device_modalias; __add_preferred_console; __bpf_strncasecmp |
| loading | program must be sleepable to call sleepable kfunc _copy_from_user | 165 | ____sys_sendmsg; __copy_siginfo_from_user; __get_filter |
| loading | R0 invalid mem access 'scalar' | 145 | __bpf_sk_lookup; __cgroup_account_cputime; __cgroup_account_cputime_field |
| loading | R2 invalid mem access 'scalar' | 131 | __access_remote_vm; __btf_verifier_log_type; __cpuhp_state_remove_instance |
| loading | verifier bug: invalid PTR_TO_BTF_ID register for type match | 116 | ___neigh_create; __blk_mq_end_request_acct; __bpf_prog_exit_sleepable |
| loading | R3 invalid mem access 'scalar' | 97 | __bpf_offload_dev_netdev_register; __dequeue_entity; __netdev_name_node_alt_destroy |
| loading | invalid access to memory, mem_size=8 off=8 size=8 | 97 | __bh_read_batch; __do_pipe_flags; __memcat_p |
| loading | R8 invalid mem access 'scalar' | 91 | __icmp_send; __reset_stat_session; __rtnl_unregister_many |
| loading | R7 invalid mem access 'scalar' | 89 | __es_insert_extent; __pci_restore_msi_state; __perf_pmu_remove |
| loading | math between mem_or_null pointer and register with unbounded min value is not allowed | 87 | ___p4d_free_tlb; ___pmd_free_tlb; ___pud_free_tlb |
| loading | R2 invalid mem access 'untrusted_ptr_or_null_' | 81 | __del_gendisk; __generic_remap_file_range_prep; __initstub__kmod_fsnotify__393_728_fsnotify_init1 |
| loading | same insn cannot be used with different pointers (scalar vs scalar) | 80 | ____ip_mc_inc_group; __block_write_begin_int; __futex_hash |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs trusted_ptr_) | 77 | __assign_resources_sorted; __blk_flush_plug; __bpf_prog_dev_bound_init |
| loading | R1 must be referenced or trusted | 76 | __console_rewind_all; __d_lookup_rcu; acpi_fwnode_get_named_child_node |
| loading | invalid func unknown#976 | 74 | __x64_sys_fstat; __x64_sys_fstatfs; __x64_sys_fstatfs64 |
| loading | R3 invalid mem access 'mem_or_null' | 71 | __bpf_xdp_load_bytes; __execmem_cache_free; acpi_ex_extract_from_field |
| loading | Helper has invalid btf_id in R1 | 68 | __bpf_prog_enter_recur; __bpf_prog_enter_recur_rcu; __bpf_prog_exit_recur |
| loading | math between trusted_ptr_ pointer and register with unbounded min value is not allowed | 64 | __free_slab; __isolate_free_page; __p4d_alloc |
| loading | R4 invalid mem access 'scalar' | 63 | __bitmap_shift_right; __x64_sys_timerfd_settime; bpf_btf_find_by_name_kind |
| loading | recursive call from __nla_validate_parse() to __nla_validate_parse() | 57 | __nla_parse; __nla_validate; __nla_validate_parse |
| loading | invalid access to memory, mem_size=1 off=0 size=8 | 56 | aa_put_buffer; ebpfos_kop_in16_emit_x86; ebpfos_kop_in32_emit_x86 |
| loading | R1 invalid mem access 'ptr_or_null_' | 53 | __kthread_parkme; __register_binfmt; __request_region |
| loading | R9 invalid mem access 'scalar' | 51 | __es_remove_extent; __flush_work; __rcu_free_sheaf_prepare |
| loading | R2 32-bit pointer arithmetic prohibited | 49 | __bpf_offload_dev_netdev_unregister; __genradix_free; __neigh_fill_info |
| loading | same insn cannot be used with different pointers (untrusted_ptr_or_null_ vs untrusted_ptr_or_null_) | 47 | __locks_insert_block; __oom_kill_process; __pwq_activate_work |
| loading | R1 type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_, percpu_ptr_or_null_, percpu_rcu_ptr_or_null_, percpu_trusted_ptr_or_null_, percpu_untrusted_ptr_or_null_, percpu_untrusted_mem, rdonly_percpu_untrusted_mem | 46 | __napi_busy_loop; __sk_free; aa_create_aafs |
| loading | value -17179869184 makes rdonly_mem pointer be out of bounds | 46 | __css_rstat_updated; active_load_balance_cpu_stop; arch_scale_cpu_capacity |
| loading | R5 invalid mem access 'scalar' | 45 | __early_make_pgtable; __enqueue_entity; __xdp_return |
| loading | math between mem pointer and register with unbounded min value is not allowed | 45 | __bpf_array_map_seq_show; __gup_longterm_locked; __hmac_sha256_final |
| loading | sleepable global function do_getname() called in non-sleepable prog | 43 | __getname_maybe_null; __x64_sys_chdir; __x64_sys_chroot |
| loading | R3 invalid mem access 'untrusted_ptr_or_null_' | 41 | __blk_mq_get_tag; __ext4_ext_check; __neigh_update |
| loading | invalid func unknown#1072 | 41 | __apply_to_page_range; __bpf_map_area_alloc; __get_user_pages |
| loading | value -17179869184 makes trusted_ptr_ pointer be out of bounds | 40 | __label_remove; __reuseport_detach_closed_sock; __zone_watermark_ok |
| loading | value -2147483648 makes mem pointer be out of bounds | 39 | __d_path; __sprint_symbol; aa_print_debug_params |
| loading | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 36 | __irq_work_queue_local; __perf_event_read_cpu; __tasklet_hi_schedule |
| loading | value -2147483648 makes mem_or_null pointer be out of bounds | 35 | __set_print_fmt; anon_inodefs_dname; blk_mq_hw_sysfs_cpus_show |
| loading | R1 32-bit pointer arithmetic prohibited | 34 | __ip_options_compile; __mt_destroy; __netlink_lookup |
| loading | R1 invalid mem access 'trusted_ptr_or_null_' | 34 | __bpf_list_add; __ip_append_data; aa_unix_file_perm |
| loading | R2 unbounded memory access, make sure to bounds check any such access | 32 | __register_nmi_handler; __vmap_pages_range_noflush; alarm_forward_now |
| loading | R5 invalid mem access 'untrusted_ptr_or_null_' | 31 | __audit_mq_open; __hw_addr_list_snapshot; __ptrace_may_access |
| loading | R6 invalid mem access 'trusted_ptr_or_null_' | 31 | __free_rcu; __rhashtable_init_noprof; __tcp_sock_set_cork |
| loading | R4 invalid mem access 'untrusted_ptr_or_null_' | 28 | __e820__mapped_all; __ext4_handle_dirty_metadata; __ext4_journal_start_reserved |
| loading | value -17179869184 makes percpu_ptr_ pointer be out of bounds | 28 | __bpf_local_storage_insert_cache; __bpf_ringbuf_reserve; __common_interrupt |
| loading | R0 invalid mem access 'untrusted_ptr_or_null_' | 27 | __audit_mq_sendrecv; __splice_segment; __tty_insert_flip_string_flags |
| loading | R1 is ptr_device invalid negative access: off=-176 | 27 | block_devnode; block_uevent; cache_type_show |
| loading | R2 max value is outside of the allowed memory range | 27 | __initstub__kmod_cacheinfo__343_820_cache_ap_registerearly; __p4_pmu_enable_event; __pci_reset_function_locked |
| loading | R8 invalid mem access 'untrusted_ptr_or_null_' | 27 | __netif_mp_close_rxq; aa_str_perms; acpi_rs_match_vendor_resource |
| loading | R1 is ptr_inode invalid negative access: off=-72 | 26 | mem_rw; mountinfo_open; mounts_open |
| loading | R6 invalid mem access 'untrusted_ptr_or_null_' | 26 | acpi_ps_parse_aml; aot_build_elf; arp_filter |
| loading | R12 invalid mem access 'scalar' | 25 | __x64_sys_fanotify_mark; aa_unix_accept_perm; acpi_ex_data_table_space_handler |
| loading | R4 is ptr_device invalid negative access: off=-32 | 25 | collisions_show; multicast_show; netstat_show |
| loading | invalid func unknown#2048 | 25 | __kfifo_to_user; __kfifo_to_user_r; __x64_sys_mincore |
| loading | value -2147483648 makes trusted_ptr_ pointer be out of bounds | 25 | __acpi_device_uevent_modalias; __static_call_init; apply_alternatives |
| loading | R2 invalid mem access 'ptr_or_null_' | 24 | __cgroup_procs_write; __x64_sys_mprotect; acpi_os_map_iomem |
| loading | R7 invalid mem access 'untrusted_ptr_or_null_' | 24 | __inet_hash_connect; __next_ns; __x64_sys_getcwd |
| loading | math between trusted_ptr_ pointer and 7046029254386353131 is not allowed | 24 | __wait_on_freeing_inode; assign_work; bd_abort_claiming |
| loading | R1 unbounded memory access, make sure to bounds check any such access | 23 | __pci_config_acs; alarm_try_to_cancel; alarmtimer_fired |
| loading | R6 is ptr_inode invalid negative access: off=-144 | 23 | __ext4_expand_extra_isize; __ext4_get_inode_loc; __ext4_new_inode |
| loading | R4 invalid mem access 'mem_or_null' | 22 | __bpf_get_task_stack; __bpf_skb_load_bytes; __sha256_update |
| loading | R3 unbounded memory access, make sure to bounds check any such access | 21 | __acpi_get_override_irq; aa_path_name; alarm_expires_remaining |
| loading | math between trusted_ptr_ pointer and 8224014511697361600 is not allowed | 21 | __sync_dirty_buffer; __xattr_check_inode; bh_uptodate_or_lock |
| loading | value -154618822656 makes rdonly_mem pointer be out of bounds | 21 | __eoi_ioapic_pin; __ioapic_write_entry; alloc_ioapic_saved_registers |
| loading | R1 type=scalar expected=fp | 20 | __import_iovec; __kernfs_iattrs; __kernfs_remove |
| loading | R3 max value is outside of the allowed memory range | 20 | __sha256_final; acpi_ds_build_internal_object; acpi_ps_append_arg |
| loading | R7 invalid mem access 'untrusted_btf_func_or_null' | 20 | bpf_xdp_link_attach; dev_ifsioc; dev_ioctl |
| loading | R9 invalid mem access 'untrusted_ptr_or_null_' | 20 | __follow_mount_rcu; __inet_bhash2_update_saddr; __netlink_change_ngroups |
| loading | value -17179869184 makes rdonly_trusted_ptr_ pointer be out of bounds | 19 | __pci_set_power_state; audit_match_class; audit_register_class |
| loading | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | 18 | cpu_show_common; cpu_show_gds; cpu_show_indirect_target_selection |
| loading | R7 is ptr_inode invalid negative access: off=-144 | 18 | __ext4_xattr_set_credits; _ext4_get_block; empty_inline_dir |
| loading | R8 is ptr_inode invalid negative access: off=-144 | 18 | __ext4_add_entry; __ext4_mark_inode_dirty; check_igot_inode |
| loading | invalid size of register spill | 18 | __x64_sys_fanotify_init; acpi_ut_acquire_mutex; bpf_test_run_xdp_live |
| loading | value -17179869184 makes mem pointer be out of bounds | 18 | __aa_label_next_not_in_set; __vec_find; aa_getprocattr |
| loading | R6 invalid mem access 'mem_or_null' | 17 | __bpf_getsockopt; __build_skb_around; __kprobe_event_gen_cmd_start |
| loading | arg#0 has unsupported set of tags | 17 | bpf_ebpfos_x86_buffer_fault_load16; bpf_ebpfos_x86_buffer_fault_load16_address_seed; bpf_ebpfos_x86_buffer_fault_load32 |
| loading | R1 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 16 | adjust_ptr_min_max_vals; bpf_is_state_visited; check_kfunc_mem_size_reg |
| loading | R9 is ptr_list_head invalid negative access: off=-8 | 16 | acpi_nvs_for_each_region; anon_vma_clone; cgroup_transfer_tasks |
| loading | access beyond struct list_head at off 52 size 4 | 16 | __page_pool_alloc_page_order; anon_pipe_put_page; generic_pipe_buf_get |
| loading | invalid access to memory, mem_size=536 off=-144 size=8 | 16 | ext4_clear_blocks; ext4_clu_mapped; ext4_delete_entry |
| loading | value -17179869184 makes ptr_ pointer be out of bounds | 16 | bpf_res_spin_unlock; bpf_res_spin_unlock_irqrestore; cgroup_e_css |
| loading | access beyond struct kref at off 0 size 8 | 15 | file_tty_write; tty_ioctl; tty_ldisc_deref |
| loading | recursive call from btf_field_ranges() to btf_field_ranges() | 15 | btf_field_ranges; check_btf_field_ranges; check_helper_call |
| loading | invalid access to map value, value_size=7 off=7 size=1 | 14 | perf_trace_dma_alloc_class; perf_trace_dma_free_class; perf_trace_dma_map |
| loading | invalid access to memory, mem_size=4 off=4 size=4 | 14 | __pci_size_bars; acpi_bus_init; acpi_osc_handshake |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | 14 | __reqsk_free; aa_change_profile; apparmor_current_getlsmprop_subj |
| loading | R1 is ptr_device invalid negative access: off=-8 | 13 | attribute_container_classdev_to_container; dsm_get_label; max_active_show |
| loading | R1 pointer += pointer prohibited | 13 | __bread_gfp; __breadahead; __free_pages_ok |
| loading | R7 invalid mem access 'trusted_ptr_or_null_' | 13 | bdi_set_strict_limit; bpf_async_update_prog_callback; ext4_fallocate |
| loading | access beyond struct refcount_struct at off 0 size 8 | 13 | __x64_sys_lsm_set_self_attr; __x64_sys_ptrace; alloc_pipe_info |
| loading | arg#0 expected pointer to stack or const struct bpf_dynptr | 13 | __bpf_dynptr_data; __bpf_dynptr_data_rw; bpf_copy_from_user_dynptr |
| loading | cannot access ptr member name with moff 0 in struct aa_policy with off 0 size 4 | 13 | __aa_create_ns; __aa_remove_ns; aa_alloc_null |
| loading | invalid access to memory, mem_size=1 off=0 size=2 | 13 | ebpfos_kop_load32_emit_x86; ebpfos_kop_pushf64_emit_x86; ebpfos_kop_read_selector_cs_emit_x86 |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 8 | 13 | __fget_files; __fget_files_rcu; __x64_sys_dup2 |
| loading | same insn cannot be used with different pointers (trusted_ptr_or_null_ vs trusted_ptr_or_null_) | 13 | __btf_struct_show; __percpu_counter_init_many; acpi_pci_link_check_possible |
| loading | R1 is ptr_fwnode_handle invalid negative access: off=-8 | 12 | acpi_attr_is_visible; acpi_ged_request_interrupt; acpi_index_show |
| loading | R1 is ptr_inode invalid negative access: off=-8 | 12 | ovl_cache_entry_new; ovl_copy_up_flags; ovl_dentry_needs_data_copy_up_locked |
| loading | R2 invalid mem access 'trusted_ptr_or_null_' | 12 | __vma_start_exclude_readers; acpi_ds_obj_stack_pop; bpf_core_parse_spec |
| loading | R3 32-bit pointer arithmetic prohibited | 12 | __skb_flow_dissect; arch_prepare_optimized_kprobe; ext4_mb_complex_scan_group |
| loading | R3 is ptr_list_head invalid negative access: off=-24 | 12 | __netdev_adjacent_dev_insert; __netdev_update_lower_level; __netdev_update_upper_level |
| loading | invalid access to memory, mem_size=1 off=4 size=1 | 12 | acpi_ut_get_expected_return_types; ebpfos_kop_clflush_emit_x86; ebpfos_kop_current_task_emit_x86 |
| loading | math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed | 12 | __sock_gen_cookie; bpf_cpumask_create; bpf_cpumask_release |
| loading | R1 max value is outside of the allowed memory range | 11 | __bitmap_clear; __bitmap_set; acpi_ds_eval_region_operands |
| loading | R8 invalid mem access 'mem_or_null' | 11 | btf_verifier_log_member; copy_remote_vm_str; match_to_cmd |
| loading | access beyond struct (anon) at off 0 size 8 | 11 | clear_tasks_mm_cpumask; dequeue_pushable_dl_task; enqueue_pushable_task |
| loading | R1 is ptr_list_head invalid negative access: off=-8 | 10 | aa_inherit_files; bpf_event_notify; cgroup_task_count |
| loading | R8 invalid mem access 'ptr_or_null_' | 10 | begin_new_exec; copy_process; do_mseal |
| loading | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | 10 | __free_event; alloc_fs_context; bio_free_folios |
| loading | invalid access to memory, mem_size=104 off=104 size=8 | 10 | __aa_transition_rlimits; aa_af_perm; aa_capable |
| loading | invalid access to memory, mem_size=12 off=12 size=4 | 10 | bpf_core_composites_match; bpf_local_storage_map_check_btf; btf_decl_tag_log |
| loading | invalid func unknown#2832 | 10 | exc_alignment_check; exc_bounds; exc_coproc_segment_overrun |
| loading | invalid func unknown#440 | 10 | __bad_area_nosemaphore; amd_pmu_v2_snapshot_branch_stack; bad_area_nosemaphore |
| loading | invalid read from stack R2 off=0 size=1 | 10 | native_kop_nop_size; netdev_port_same_parent_id; ovl_create_temp |
| loading | program must be sleepable to call sleepable kfunc strncpy_from_user | 10 | __x64_sys_memfd_create; __x64_sys_prctl; bpf_copy_from_user_str |
| loading | value -1374389534720 makes ptr_ pointer be out of bounds | 10 | print_other_cpu_stall; rcu_check_boost_fail; rcu_dump_cpu_stacks |
| loading | R1 is ptr_inode invalid negative access: off=-48 | 9 | proc_get_parent_data; proc_misc_d_delete; proc_misc_d_revalidate |
| loading | R2 invalid mem access 'mem_or_null' | 9 | _get_random_bytes; aa_match_to_prot; acpi_parse_entries_array |
| loading | R2 is ptr_list_head invalid negative access: off=-8 | 9 | __cgroup_task_count; __clocksource_select; cgroup_destroy_locked |
| loading | R2 pointer \|= pointer prohibited | 9 | __initstub__kmod_init__343_51_pci_arch_init3; __trace_trigger_soft_disabled; __x64_sys_reboot |
| loading | R5 invalid mem access 'mem_or_null' | 9 | __bpf_xdp_store_bytes; __hmac_sha256_preparekey; acpi_ut_copy_isimple_to_esimple |
| loading | R6 invalid mem access 'ptr_or_null_' | 9 | dyn_event_release; identify_secondary_cpu; kernel_read_file_from_path_initns |
| loading | R6 is ptr_callback_head invalid negative access: off=-8 | 9 | __dev_map_entry_free; __tlb_remove_table_one_rcu; ext4_destroy_system_zone |
| loading | R6 is ptr_inode invalid negative access: off=-72 | 9 | ext4_free_in_core_inode; pid_revalidate; proc_evict_inode |
| loading | R8 invalid mem access 'trusted_ptr_or_null_' | 9 | __d_move; cap_convert_nscap; handle_dots |
| loading | R8 is ptr_list_head invalid negative access: off=-8 | 9 | __tty_hangup; available_clocksource_show; event_triggers_call |
| loading | R9 invalid mem access 'ptr_or_null_' | 9 | acpi_tb_copy_dsdt; copy_fpstate_to_sigframe; do_user_addr_fault |
| loading | invalid access to memory, mem_size=1 off=32 size=8 | 9 | buffer_fault_load16_emit; buffer_fault_load32_emit; buffer_fault_load64_emit |
| loading | invalid func unknown#2144 | 9 | __early_set_fixmap; __percpu_ref_switch_mode; __static_call_update_early |
| loading | math between rdonly_mem pointer and register with unbounded min value is not allowed | 9 | acpi_rs_create_pci_routing_table; ethtool_rxfh_can_resize; gid_m_start |
| loading | program must be sleepable to call sleepable kfunc check_zeroed_user | 9 | __x64_sys_file_setattr; __x64_sys_getxattrat; __x64_sys_listns |
| loading | same insn cannot be used with different pointers (fp vs fp) | 9 | __blk_mq_sched_dispatch_requests; dattrs_equal; devres_release_all |
| loading | same insn cannot be used with different pointers (ptr_ vs ptr_) | 9 | __alloc_frozen_pages_noprof; __build_all_zonelists; acpi_ns_root_initialize |
| loading | R1 is ptr_inode invalid negative access: off=-144 | 8 | ext4_da_write_begin; ext4_da_write_end; ext4_ext_index_trans_blocks |
| loading | R2 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 8 | adjust_reg_min_max_vals; check_buffer_size_reg; check_ctx_access |
| loading | R3 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 8 | bpf_explored_state; check_native_callback_arg; check_return_code |
| loading | R5 invalid mem access 'trusted_ptr_or_null_' | 8 | __dequeue_signal; arch_dup_task_struct; cg_skb_is_valid_access |
| loading | R9 is ptr_inode invalid negative access: off=-144 | 8 | __ext4_read_dirblock; __ext4_unlink; ext4_bmap |
| loading | arg#1 reference type('UNKNOWN (anon)') candidate matching error: -22 | 8 | audit_cb.23135; audit_cb.23251; audit_cb.23357 |
| loading | recursive call from native_pointer_word() to native_pointer_word() | 8 | btf_check_subprog_call; btf_native_pointer_word; btf_native_record_entry_contract |
| loading | recursive call from replace() to resize() | 8 | fib_insert_alias; fib_remove_alias; fib_table_delete |
| loading | sleepable global function __htab_map_lookup_and_delete_batch() called in non-sleepable prog | 8 | htab_lru_map_lookup_and_delete_batch; htab_lru_map_lookup_batch; htab_lru_percpu_map_lookup_and_delete_batch |
| loading | value -34359738368 makes rdonly_mem pointer be out of bounds | 8 | __pskb_trim_head; cpu_init_replace_early_idt; idt_setup_early_pf |
| loading | value -68719476736 makes trusted_ptr_ pointer be out of bounds | 8 | __sk_msg_free; __sk_msg_free_partial; acpi_power_transition |
| loading | R0 32-bit pointer arithmetic prohibited | 7 | __free_frozen_pages; bpf_fentry_test4; bpf_fentry_test5 |
| loading | R0 invalid mem access 'mem_or_null' | 7 | acpi_table_show; ebpfos_kop_atomic32_emit_x86; execmem_fill_trapping_insns |
| loading | R1 is ptr_inode invalid negative access: off=-140 | 7 | ext4_clear_inode_es; ext4_convert_inline_data_nolock; ext4_create_inline_data |
| loading | R1 is ptr_list_head invalid negative access: off=-16 | 7 | failover_slave_register; flow_block_cb_setup_simple; netdev_master_upper_dev_get |
| loading | R12 invalid mem access 'untrusted_ptr_or_null_' | 7 | acpi_hw_get_gpe_block_status; acpi_hw_get_gpe_status; bio_will_gap |
| loading | R2 bitwise operator \|= on pointer prohibited | 7 | __mutex_lock; __mutex_lock_interruptible_slowpath; __mutex_lock_killable_slowpath |
| loading | R2 is ptr_list_head invalid negative access: off=-24 | 7 | acpi_device_add; add_wait_queue; add_wait_queue_priority |
| loading | R3 invalid mem access 'ptr_or_null_' | 7 | __initstub__kmod_binfmt_elf__485_2142_init_elf_binfmt1; __initstub__kmod_binfmt_script__305_156_init_script_binfmt1; bpf_get_raw_tracepoint |
| loading | R3 pointer arithmetic with >>= operator prohibited | 7 | __arch_prepare_bpf_trampoline; __ipv4_neigh_lookup_noref; arch_bpf_trampoline_size |
| loading | R7 32-bit pointer arithmetic prohibited | 7 | bio_add_vmalloc_chunk; ext4_mb_seq_groups_show; ext4_try_to_trim_range |
| loading | R7 invalid mem access 'ptr_or_null_' | 7 | __detach_global_ctx_data; balance_dirty_pages; current_objcg_update |
| loading | access beyond struct spinlock at off 0 size 8 | 7 | __split_vma; ep_item_poll; ep_remove |
| loading | invalid access to memory, mem_size=1 off=16 size=8 | 7 | ebpfos_kop_cpuid_emit_x86; movzx16rm8_emit; movzx32rm16_emit |
| loading | invalid access to memory, mem_size=1 off=2 size=1 | 7 | ebpfos_kop_frame_address0_emit_x86; ebpfos_kop_read_cr0_emit_x86; ebpfos_kop_read_cr2_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=6 size=1 | 7 | __trace_find_cmdline; ebpfos_kop_local_add64_emit_x86; ebpfos_kop_local_cmpxchg64_emit_x86 |
| loading | invalid access to memory, mem_size=2 off=2 size=1 | 7 | __static_call_transform; acpi_ex_get_name_string; acpi_ns_lookup |
| loading | invalid access to memory, mem_size=72 off=72 size=8 | 7 | acpi_data_show; flush_bufs; free_buf |
| loading | invalid access to memory, mem_size=9 off=9 size=1 | 7 | acpi_ev_install_handler; acpi_ev_reg_run; acpi_get_object_info |
| loading | invalid func unknown#880 | 7 | cpu_init; exc_int3; fpu__init_cpu |
| loading | math between trusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 7 | __free_one_page; folio_add_pin; gup_put_folio |
| loading | misaligned access off (0x0; 0xfffffffffffffffe)+0 size 4 | 7 | __sk_receive_skb; __sock_queue_rcv_skb; dev_loopback_xmit |
| loading | value -137438953472 makes trusted_ptr_or_null_ pointer be out of bounds | 7 | pci_assign_resource; pci_claim_resource; pci_release_resource |
| loading | R0 unbounded memory access, make sure to bounds check any such access | 6 | blake2s_final; seq_put_decimal_ull_width; show_sb_opts |
| loading | R1 is ptr_list_head invalid negative access: off=-24 | 6 | __locks_wake_up_blocks; __wake_up_common; fwnode_links_purge_suppliers |
| loading | R1 pointer arithmetic with >>= operator prohibited | 6 | __ipv4_neigh_lookup; d_alloc_parallel; ip_neigh_gw4 |
| loading | R12 invalid mem access 'trusted_ptr_or_null_' | 6 | __ip_make_skb; do_shrink_slab; memblock_add_range |
| loading | R2 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 6 | collapse_large_pages; enable_instances; ioremap_page_range |
| loading | R2 is ptr_inode invalid negative access: off=-656 | 6 | __filemap_get_folio_mpol; do_dentry_open; do_writepages |
| loading | R2 is ptr_list_head invalid negative access: off=-32 | 6 | gro_complete; gro_find_complete_by_type; gro_find_receive_by_type |
| loading | R3 invalid mem access 'trusted_ptr_or_null_' | 6 | __perf_tp_event_target_task; check_special_kfunc; event_pid_write |
| loading | R4 invalid mem access 'trusted_ptr_or_null_' | 6 | __pci_read_base; __queue_work; bpf_sk_storage_diag_put |
| loading | R6 is ptr_inode invalid negative access: off=-40 | 6 | ext4_append; ext4_ext_truncate; ext4_ind_truncate |
| loading | R6 is ptr_list_head invalid negative access: off=-8 | 6 | __rmqueue_pcplist; module_get_kallsym; netns_bpf_pernet_pre_exit |
| loading | R6 is ptr_sched_dl_entity invalid negative access: off=-412 | 6 | dequeue_dl_entity; enqueue_dl_entity; replenish_dl_entity |
| loading | R7 invalid mem access 'mem_or_null' | 6 | __kfifo_out; __kfifo_out_peek; filldir |
| loading | R7 is ptr_list_head invalid negative access: off=-16 | 6 | ___slab_alloc; __netlink_deliver_tap; __perf_event_task_sched_in |
| loading | R7 unbounded memory access, make sure to bounds check any such access | 6 | alarm_start; dev_xdp_install; early_serial_setup |
| loading | invalid access to memory, mem_size=1 off=7 size=4 | 6 | percpu_area_regstore16_emit; percpu_area_regstore64_emit; percpu_area_regstore8_emit |
| loading | invalid access to memory, mem_size=1 off=8 size=8 | 6 | __func_get_name; ntstore32_emit; ntstore64_emit |
| loading | invalid access to memory, mem_size=352 off=352 size=8 | 6 | __aa_path_perm; aa_profile_af_perm; aa_profile_ns_perm |
| loading | invalid access to memory, mem_size=4 off=4 size=1 | 6 | btf_pointer_flags; gen_new_estimator; kfunc_pointer_flags |
| loading | invalid read from stack R1 off=0 size=1 | 6 | devt_from_devname; event_enable_read; nla_put_ifalias |
| loading | math between ptr_or_null_ pointer and register with unbounded min value is not allowed | 6 | ___d_drop; __d_lookup; __d_lookup_rcu_op_compare |
| loading | math between trusted_ptr_or_null_ pointer and 7046029254386353131 is not allowed | 6 | folio_wait_bit_common; folio_wake_bit; iomap_dio_complete |
| loading | math between trusted_ptr_or_null_ pointer and 8224014511697361600 is not allowed | 6 | ext4_xattr_release_block; jbd2_journal_release_jbd_inode; tasklet_clear_sched |
| loading | same insn cannot be used with different pointers (ptr_or_null_ vs ptr_or_null_) | 6 | blk_mq_update_tag_set_shared; bpf_prog_pack_alloc; register_pernet_operations |
| loading | value -2147483648 makes fp pointer be out of bounds | 6 | acpi_sleep_init; dbg_pnp_show_option; kernel_bind |
| loading | value -34359738368 makes trusted_ptr_ pointer be out of bounds | 6 | ext4_mb_discard_lg_preallocations; free_frozen_page_commit; free_pcppages_bulk |
| loading | value -51539607552 makes rdonly_mem pointer be out of bounds | 6 | apply_microcode_amd; collect_cpu_info_amd; microcode_bsp_resume |
| loading | value -8589934592 makes trusted_ptr_ pointer be out of bounds | 6 | amd_pmu_addr_offset; btf_field_iter_next; hvc_alloc |
| loading | R0 bitwise operator \|= on pointer prohibited | 5 | down_read; down_read_interruptible; down_read_killable |
| loading | R0 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 5 | __check_mem_access; check_map_access_type; check_stack_write |
| loading | R1 is ptr_hlist_node invalid negative access: off=-40 | 5 | console_resume_all; console_suspend_all; get_init_console_seq |
| loading | R1 is ptr_list_head invalid negative access: off=-32 | 5 | __device_links_no_driver; __purge_vmap_area_lazy; _vm_unmap_aliases |
| loading | R1 must be a rcu pointer | 5 | bpf_task_from_pid; bpf_task_from_vpid; bpf_task_work_schedule |
| loading | R12 32-bit pointer arithmetic prohibited | 5 | __ioread64_lo_hi; __ioread64be_hi_lo; __iowrite64_lo_hi |
| loading | R12 invalid mem access 'mem_or_null' | 5 | bpf_obj_name_cpy; ebpfos_kop_atomic64_emit_x86; memcpy_and_pad |
| loading | R2 is ptr_inode invalid negative access: off=-144 | 5 | ext4_link; ext4_map_create_blocks; ext4_mb_scan_groups_xa_range |
| loading | R2 is ptr_list_head invalid negative access: off=-16 | 5 | netdev_master_upper_dev_get_rcu; put_master_ifindex; rtnl_have_link_slave_info |
| loading | R2 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 5 | ring_buffer_alloc_read_page; ring_buffer_lock_reserve; ring_buffer_read_start |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 5 | intel_pmu_disable_event; p4_pmu_enable_event; perf_clear_dirty_counters |
| loading | R3 is ptr_inode invalid negative access: off=-656 | 5 | __folio_start_writeback; file_ra_state_init; filemap_writeback |
| loading | R3 min value is negative, either use unsigned index or do a if (index >=0) check. | 5 | __show_mem; ext4_mark_bitmap_end; native_send_call_func_ipi |
| loading | R4 invalid mem access 'ptr_or_null_' | 5 | __iomap_dio_rw; __x64_sys_getpriority; __x64_sys_setpriority |
| loading | R5 is ptr_btf_id_set8 invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 5 | buffer_context_filter; ebpfos_kprog_component_filter; rdmsr_context_filter |
| loading | R6 unbounded memory access, make sure to bounds check any such access | 5 | __smpboot_create_thread; cacheinfo_cpu_online; ntp_adjtimex |
| loading | R8 unbounded memory access, make sure to bounds check any such access | 5 | base64_decode; copy_strings_kernel; dname_to_vma_addr |
| loading | R9 32-bit pointer arithmetic prohibited | 5 | __udp4_lib_err_encap; icmp_ext_append; ip_check_defrag |
| loading | R9 invalid mem access 'trusted_ptr_or_null_' | 5 | bpf_jit_subprogs; btf_repeat_fields; build_change_hat |
| loading | cannot access ptr member queuedata with moff 0 in struct request_queue with off 0 size 4 | 5 | __blk_mq_alloc_driver_tag; __blk_mq_free_request; __blk_mq_requeue_request |
| loading | invalid access to memory, mem_size=16 off=16 size=1 | 5 | __ip_options_echo; acpi_ut_verify_cdat_checksum; ext4_xattr_list_entries |
| loading | invalid access to memory, mem_size=16 off=16 size=8 | 5 | __perf_read_group_add; acpi_ex_system_memory_space_handler; drop_collected_paths |
| loading | invalid access to memory, mem_size=32 off=32 size=8 | 5 | copy_text_view; init_kprobes; property_entry_free_data |
| loading | invalid func unknown#1952 | 5 | exc_coprocessor_error; exc_simd_coprocessor_error; exc_spurious_interrupt_bug |
| loading | invalid func unknown#3216 | 5 | change_protection; handle_mm_fault; initialize_tlbstate_and_flush |
| loading | kernel function folio_mark_dirty args#0 expected pointer to STRUCT folio but R1 has a pointer to STRUCT list_head | 5 | __bio_release_pages; bio_set_pages_dirty; block_page_mkwrite |
| loading | math between mem_or_null pointer and 7046029254386353131 is not allowed | 5 | __var_waitqueue; alloc_ucounts; get_kprobe |
| loading | value -1683627180032 makes rdonly_mem pointer be out of bounds | 5 | serial8250_get_port; serial8250_resume_port; serial8250_setup_port |
| loading | value -2147483648 makes rdonly_mem pointer be out of bounds | 5 | audit_receive; cmp_ex_sort; ext4_fc_replay |
| loading | value -2302102470656 makes mem pointer be out of bounds | 5 | bpf_find_containing_subprog; bpf_subprog_returns_two_regs; btf_prepare_func_args |
| loading | value -34359738368 makes percpu_ptr_or_null_ pointer be out of bounds | 5 | console_lock_spinning_disable_and_check; console_srcu_read_unlock; device_links_read_unlock |
| loading | value -85899345920 makes rdonly_mem pointer be out of bounds | 5 | __cpuhp_invoke_callback_range; __cpuhp_state_add_instance_cpuslocked; cpuhp_invoke_callback |
| loading | R1 is ptr_inode invalid negative access: off=-32 | 4 | ovl_dir_cache; ovl_dir_cache_free; ovl_lowerdata_redirect |
| loading | R1 is ptr_inode invalid negative access: off=-656 | 4 | __folio_mark_dirty; __mark_inode_dirty; bdev_fput |
| loading | R1 is ptr_ucounts invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 4 | dec_rlimit_ucounts; do_dec_rlimit_put_ucounts; inc_rlimit_get_ucounts |
| loading | R1 pointer arithmetic on btf_func prohibited | 4 | backing_file_mmap; do_mmap; load_elf_binary |
| loading | R2 is not a scalar | 4 | __apply_microcode; __apply_microcode_amd; perf_restore_debug_store |
| loading | R2 is ptr_bpf_map invalid variable offset: off=352, var_off=(0x0; 0x7fffffff8) | 4 | __fd_array_map_delete_elem; array_map_update_elem; bpf_fd_array_map_update_elem |
| loading | R2 is ptr_ext4_ext_path invalid variable offset: off=16, var_off=(0x0; 0x3ffff0) | 4 | ext4_ext_replay_set_iblocks; ext4_ext_replay_shrink_inode; ext4_ext_replay_update_ex |
| loading | R2 min value is negative, either use unsigned index or do a if (index >=0) check. | 4 | __reserve_bp_slot; apic_update_irq_cfg; inet_bhash2_conflict |
| loading | R4 is ptr_list_head invalid negative access: off=-16 | 4 | __strn_find_child; alternatives_text_reserved; link_css_set |
| loading | R4 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 4 | ring_buffer_empty_cpu; ring_buffer_map_dup; ring_buffer_record_disable_cpu |
| loading | R4 unbounded memory access, make sure to bounds check any such access | 4 | __blk_mq_alloc_requests; blk_mq_sched_bio_merge; iter_active_depths_differ |
| loading | R5 invalid mem access 'ptr_or_null_' | 4 | intel_pmu_pebs_data_source_adl; intel_pmu_pebs_data_source_arl_h; intel_pmu_pebs_data_source_lnl |
| loading | R6 is ptr_device invalid negative access: off=-968 | 4 | gro_flush_timeout_store; napi_defer_hard_irqs_store; netdev_lock_store |
| loading | R6 is ptr_list_head invalid negative access: off=-40 | 4 | dev_alloc_name; dev_prep_valid_name; netif_change_name |
| loading | R6 is ptr_work_struct invalid negative access: off=-8 | 4 | acpi_os_execute_deferred; aio_fsync_work; irq_affinity_notify |
| loading | R7 is ptr_hlist_node invalid negative access: off=-40 | 4 | __initstub__kmod_printk__563_4465_printk_late_init7; console_force_preferred_locked; printk_kthreads_shutdown |
| loading | R7 is ptr_inode invalid negative access: off=-48 | 4 | proc_getattr; proc_reg_open; proc_root_lookup |
| loading | R7 is ptr_list_head invalid negative access: off=-8 | 4 | kprobe_optimizer_thread; kthreads_update_affinity; shadow_lru_isolate |
| loading | R8 min value is negative, either use unsigned index or do a if (index >=0) check. | 4 | bitmap_cut; unit_free; univ8250_console_setup |
| loading | R9 max value is outside of the allowed memory range | 4 | kernel_ident_mapping_init; phys_pmd_init; phys_pte_init |
| loading | R9 unbounded memory access, make sure to bounds check any such access | 4 | ioapic_resume; percpu_counter_cpu_dead; populate_cand_cache |
| loading | access beyond struct inode at off 552 size 8 | 4 | ovl_copy_up_end; ovl_copy_up_start; ovl_llseek |
| loading | access beyond struct list_head at off 32 size 4 | 4 | flow_indr_dev_register; flow_indr_dev_unregister; mb_cache_destroy |
| loading | access beyond struct sock at off 752 size 8 | 4 | __unix_dgram_recvmsg; unix_read_skb; unix_stream_read_generic |
| loading | dereference of modified percpu_ptr_ ptr R1 off=8 disallowed | 4 | find_get_block_common; lapic_online; page_alloc_cpu_dead |
| loading | invalid access to memory, mem_size=1 off=0 size=15 | 4 | __copy_instruction; __recover_optprobed_insn; insn_fetch_from_user_inatomic |
| loading | invalid access to memory, mem_size=1 off=4 size=2 | 4 | ebpfos_kop_clflushopt_emit_x86; ebpfos_kop_cli_save_emit_x86; ebpfos_kop_clwb_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=40 size=8 | 4 | buffer_fault_load16_address_seed_emit; buffer_fault_load32_address_seed_emit; buffer_fault_load64_address_seed_emit |
| loading | invalid access to memory, mem_size=1 off=6 size=4 | 4 | percpu_area_regstore32_emit; percpu_area_xadd32_emit; percpu_regstore32_emit |
| loading | invalid access to memory, mem_size=24 off=24 size=8 | 4 | __get_xps_queue_idx; bpf_xdp_pull_data; longest_prefix_match |
| loading | invalid access to memory, mem_size=8 off=16 size=4 | 4 | __bpf_get_stackid; alloc_uid; find_user |
| loading | invalid access to memory, mem_size=8 off=24 size=8 | 4 | free_pids; rtnl_dev_get; rtnl_newlink_create |
| loading | invalid access to memory, mem_size=9216 off=9240 size=4 | 4 | acpi_ioapic_registered; mp_find_ioapic; mp_ioapic_registered |
| loading | invalid func unknown#1000 | 4 | __get_unmapped_area; __x64_sys_mremap; arch_get_unmapped_area_topdown |
| loading | invalid func unknown#2208 | 4 | __x64_sys_gettimeofday; ns_ioctl; raw_getsockopt |
| loading | invalid read from stack R2 off=0 size=8 | 4 | clean_bdev_aliases; mapping_try_invalidate; mpage_prepare_extent_to_map |
| loading | math between percpu_mem_or_null pointer and register with unbounded min value is not allowed | 4 | pcpu_copy_value; pcpu_init_value; snmp_fold_field |
| loading | same insn cannot be used with different pointers (rdonly_trusted_ptr_ vs rdonly_trusted_ptr_) | 4 | acpi_remove_sci_handler; pci_setup; pci_setup_device |
| loading | sleepable global function do_faccessat() called in non-sleepable prog | 4 | __x64_sys_access; __x64_sys_faccessat; __x64_sys_faccessat2 |
| loading | sleepable global function ethtool_rxnfc_copy_struct() called in non-sleepable prog | 4 | ethtool_get_rxfh_fields; ethtool_get_rxnfc; ethtool_set_rxfh_fields |
| loading | sleepable global function path_listxattrat() called in non-sleepable prog | 4 | __x64_sys_flistxattr; __x64_sys_listxattr; __x64_sys_listxattrat |
| loading | sleepable global function path_removexattrat() called in non-sleepable prog | 4 | __x64_sys_fremovexattr; __x64_sys_lremovexattr; __x64_sys_removexattr |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=24, var_off=(0x0; 0x1fffffffe0) | 3 | acpi_ns_load_table; acpi_tb_delete_namespace_by_owner; acpi_tb_get_owner_id |
| loading | R1 is ptr_inode invalid negative access: off=-218 | 3 | __read_extent_tree_block; ext4_ext_calc_credits_for_single_extent; ext4_ext_try_to_merge_right |
| loading | R1 is ptr_inode invalid negative access: off=-40 | 3 | proc_sys_compare; proc_sys_delete; proc_sys_revalidate |
| loading | R1 is ptr_kobject invalid negative access: off=-24 | 3 | netdev_queue_get_ownership; netdev_queue_namespace; netdev_queue_release |
| loading | R1 is ptr_list_head invalid negative access: off=-48 | 3 | alternatives_smp_module_del; audit_tag_tree; audit_trim_trees |
| loading | R1 min value is negative, either use unsigned index or do a if (index >=0) check. | 3 | tick_check_replacement; trace_options_core_read; xdp_build_skb_from_buff |
| loading | R1 pointer arithmetic on btf_func_or_null prohibited | 3 | bpf_jit_free; nh_fill_node; rtm_dump_nexthop_cb |
| loading | R2 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 3 | __free_pages_core; free_reserved_page; has_managed_zone |
| loading | R2 type=scalar expected=fp | 3 | _copy_from_user; copy_from_user_nmi; copy_from_user_nofault |
| loading | R3 !read_ok | 3 | do_mount_setattr; module_section_image_alloc; percpu_modalloc |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x23000; 0xff8) | 3 | mlock_folio; mlock_new_folio; munlock_folio |
| loading | R3 is ptr_inode invalid negative access: off=-48 | 3 | proc_reg_mmap; proc_reg_poll; proc_reg_read_iter |
| loading | R3 is ptr_list_head invalid negative access: off=-16 | 3 | acpi_table_attr_init; event_enable_register_trigger; unix_add_edges |
| loading | R3 is ptr_list_head invalid negative access: off=-32 | 3 | gre_gro_complete; reclaim_list_global; update_cond_flag |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 3 | ring_buffer_map_get_reader; ring_buffer_read_page; ring_buffer_unmap |
| loading | R4 32-bit pointer arithmetic prohibited | 3 | ext4_mb_scan_aligned; hash_bucket; mas_wr_walk_descend |
| loading | R4 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 3 | bpf_mark_chain_precision; find_prev_entry; mark_btf_func_reg_size |
| loading | R4 is ptr_list_head invalid negative access: off=-24 | 3 | change_gro_flush_timeout; netdev_sw_irq_coalesce_default_on; tcp_update_congestion_control |
| loading | R4 is ptr_list_head invalid negative access: off=-32 | 3 | cgroup_pidlist_find; eth_gro_complete; redirty_tail_locked |
| loading | R5 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 3 | check_map_access; check_resource_leak; process_spin_lock |
| loading | R5 is ptr_rb_node invalid negative access: off=-16 | 3 | insert_vmap_area_augment; va_alloc; vmap_init_free_space |
| loading | R5 max value is outside of the allowed memory range | 3 | acpi_install_method; acpi_ps_get_depth_next; ident_pmd_init |
| loading | R5 unbounded memory access, make sure to bounds check any such access | 3 | check_stack_access_within_bounds; ext4_orphan_file_block_trigger; install_unbound_pwq |
| loading | R6 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 3 | btf_struct_ids_match; btf_struct_store_access; btf_struct_walk |
| loading | R6 is ptr_callback_head invalid negative access: off=-24 | 3 | auditd_conn_free; blk_mq_free_tags_callback; bpf_async_cb_rcu_tasks_trace_free |
| loading | R6 is ptr_inode invalid negative access: off=-32 | 3 | proc_sys_make_inode; shmem_get_inode; shmem_tmpfile |
| loading | R6 is ptr_list_head invalid negative access: off=-24 | 3 | __netdev_adjacent_dev_remove; acpi_device_del_work_fn; ext4_lazyinit_thread |
| loading | R6 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 3 | __read_end_io; mpage_read_end_io; mpage_write_end_io |
| loading | R6 is ptr_mod_tree_node invalid negative access: off=-16 | 3 | __mod_tree_insert; mod_tree_insert; module_section_image_register |
| loading | R6 is ptr_sched_entity invalid negative access: off=-108 | 3 | dequeue_entities; requeue_delayed_entity; update_curr |
| loading | R6 is ptr_tk_fast invalid variable offset: off=8, var_off=(0x0; 0x38) | 3 | ktime_get_mono_fast_ns; ktime_get_raw_fast_ns; ktime_get_real_fast_ns |
| loading | R7 is ptr_device invalid negative access: off=-144 | 3 | devt_from_partuuid; msi_bus_store; part_uevent |
| loading | R7 is ptr_inode invalid negative access: off=-16 | 3 | ovl_dir_llseek; ovl_iterate; proc_sys_evict_inode |
| loading | R7 is ptr_list_head invalid negative access: off=-56 | 3 | blk_mq_try_issue_list_directly; clockevents_resume; timekeeping_resume |
| loading | R7 is ptr_list_head invalid negative access: off=-88 | 3 | arch_optimize_kprobes; copy_tree; inode_lru_isolate |
| loading | R7 max value is outside of the allowed memory range | 3 | acpi_ut_validate_resource; ext4_xattr_inode_inc_ref_all; ident_pud_init |
| loading | R7 pointer += pointer prohibited | 3 | bd_prepare_to_claim; bpf_selem_link_map; fsnotify_sb_delete |
| loading | R8 is ptr_inode invalid negative access: off=-656 | 3 | __folio_end_writeback; folio_clear_dirty_for_io; trace_event_raw_event_writeback_write_inode_template |
| loading | R8 is ptr_inode invalid negative access: off=-72 | 3 | call_proc_get_link; ext4_fc_del; pid_getattr |
| loading | R8 is ptr_list_head invalid negative access: off=-16 | 3 | audit_add_tree_rule; kill_rules; perf_adjust_freq_unthr_context |
| loading | R8 is ptr_list_head invalid negative access: off=-24 | 3 | acpi_dev_found; ovl_cleanup_whiteouts; shmem_unuse |
| loading | R8 is ptr_list_head invalid negative access: off=-32 | 3 | eth_gro_receive; move_expired_inodes; unbind_device_store |
| loading | R9 is ptr_list_head invalid negative access: off=-16 | 3 | ctx_resched; perf_ctx_sched_task_cb; refill_sheaf |
| loading | R9 is ptr_list_head invalid negative access: off=-24 | 3 | __dev_change_net_namespace; netdev_compute_master_upper_features; plist_requeue |
| loading | R9 is ptr_list_head invalid negative access: off=-32 | 3 | elevator_find_get; netif_set_threaded; vmalloc_info_show |
| loading | access beyond struct tty_port at off 364 size 4 | 3 | uart_carrier_raised; uart_dtr_rts; uart_free_xmit_buf |
| loading | arg#0 expected pointer to map value or allocated object | 3 | bpf_list_push_back_impl; bpf_list_push_front_impl; bpf_rbtree_add_impl |
| loading | arg#0 pointer type STRUCT xregs_state must point to scalar, or struct with scalar | 3 | intel_pmu_arch_lbr_read_xsave; intel_pmu_arch_lbr_xrstors; intel_pmu_arch_lbr_xsaves |
| loading | cannot access ptr member dev with moff 0 in struct (anon) with off 0 size 4 | 3 | ipv4_sk_update_pmtu; sk_dst_check; sk_dst_get |
| loading | cannot return stack pointer to the caller | 3 | range_string; resource_or_range; resource_string |
| loading | cannot spill pointers to stack into stack frame of the caller | 3 | bio_await; bio_submit_or_kill; submit_bio_wait |
| loading | invalid access to memory, mem_size=1 off=-1 size=1 | 3 | earlycon_init; register_earlycon; repair_env_string |
| loading | invalid access to memory, mem_size=128 off=136 size=4 | 3 | fib_find_info; fib_info_hash_bucket; sock_init_data_uid |
| loading | invalid access to memory, mem_size=3 off=3 size=1 | 3 | ip4_addr_string_sa; ip6_addr_string_sa; rtc_str |
| loading | invalid access to memory, mem_size=328 off=328 size=4 | 3 | arp_solicit; perf_trace_neigh__update; perf_trace_neigh_update |
| loading | invalid access to memory, mem_size=336 off=336 size=8 | 3 | bpf_fd_reuseport_array_lookup_elem; reuseport_array_lookup_elem; ringbuf_map_mem_usage |
| loading | invalid access to memory, mem_size=520 off=520 size=8 | 3 | bpf_mprog_pos_after; bpf_mprog_pos_before; bpf_mprog_pos_exact |
| loading | invalid access to memory, mem_size=552 off=552 size=4 | 3 | _ext4_show_options; ext4_seq_options_show; ext4_show_options |
| loading | invalid access to memory, mem_size=6 off=6 size=1 | 3 | dev_vprintk_emit; l1tf_cmdline; oops_setup |
| loading | invalid access to memory, mem_size=64 off=64 size=8 | 3 | __rht_bucket_nested; nested_bucket_table_free; rht_bucket_nested_insert |
| loading | invalid access to memory, mem_size=8 off=152 size=8 | 3 | rtnl_ensure_unique_netns; rtnl_link_get_net_capable; rtnl_link_get_net_ifla |
| loading | invalid access to memory, mem_size=8 off=16 size=8 | 3 | nh_check_attr_group; nh_grp_hw_stats_report_delta; param_array_free |
| loading | invalid access to memory, mem_size=8 off=8 size=1 | 3 | acpi_cmos_rtc_space_handler; acpi_ex_field_datum_io; acpi_parse_x2apic_nmi |
| loading | invalid access to memory, mem_size=8 off=8 size=4 | 3 | acpi_parse_ioapic; acpi_parse_sapic; groups_search |
| loading | invalid access to memory, mem_size=80 off=80 size=8 | 3 | bpf_netns_link_fill_info; tcx_link_fdinfo; tcx_link_fill_info |
| loading | invalid access to memory, mem_size=9216 off=9216 size=4 | 3 | clear_IO_APIC; enable_IO_APIC; setup_IO_APIC_irqs |
| loading | invalid access to memory, mem_size=9216 off=9224 size=8 | 3 | mask_ioapic_entries; restore_ioapic_entries; save_ioapic_entries |
| loading | invalid func unknown#1240 | 3 | __x64_sys_process_madvise; fsnotify_put_group; generation_put |
| loading | invalid func unknown#616 | 3 | __x64_sys_io_cancel; fpu_xstate_prctl; lookup_ioctx |
| loading | invalid read from stack off -30+0 size 2 | 3 | __arg_track_join; arg_merge_offsets; fill_from_stack |
| loading | math between percpu_mem pointer and register with unbounded min value is not allowed | 3 | fib_nh_common_init; fib_nh_common_release; rt_fibinfo_free_cpus |
| loading | misaligned access off (0x0; 0xfffffffffffffffc)+0 size 8 | 3 | __x64_sys_getdents; __x64_sys_getdents64; __x64_sys_old_readdir |
| loading | program must be sleepable to call sleepable kfunc css_rstat_flush | 3 | __mem_cgroup_flush_stats; cgroup_base_stat_cputime_show; css_rstat_exit |
| loading | program must be sleepable to call sleepable kfunc strnlen_user | 3 | copy_strings; strndup_user; strnlen_user_nofault |
| loading | recursive call from __btf_scalar_region() to __btf_scalar_region() | 3 | __btf_scalar_region; btf_core_scalar_global; btf_type_is_scalar_region |
| loading | recursive call from __skb_datagram_iter() to __skb_datagram_iter() | 3 | __skb_datagram_iter; skb_copy_and_csum_datagram_msg; skb_copy_datagram_iter |
| loading | recursive call from free_ext_idx() to free_ext_idx() | 3 | ext4_ext_migrate; free_ext_block; free_ext_idx |
| loading | sleepable global function bpf_test_init() called in non-sleepable prog | 3 | bpf_prog_test_run_flow_dissector; bpf_prog_test_run_nf; bpf_prog_test_run_xdp |
| loading | sleepable global function do_fchmodat() called in non-sleepable prog | 3 | __x64_sys_chmod; __x64_sys_fchmodat; __x64_sys_fchmodat2 |
| loading | sleepable global function path_getxattrat() called in non-sleepable prog | 3 | __x64_sys_fgetxattr; __x64_sys_getxattr; __x64_sys_lgetxattr |
| loading | sleepable global function path_setxattrat() called in non-sleepable prog | 3 | __x64_sys_fsetxattr; __x64_sys_lsetxattr; __x64_sys_setxattr |
| loading | value -137438953472 makes trusted_ptr_ pointer be out of bounds | 3 | ___free_pages; pci_bus_clip_resource; pci_do_resource_release_and_resize |
| loading | value -17179869184 makes trusted_ptr_or_null_ pointer be out of bounds | 3 | cgroup_get_e_css; drain_stock; remove_xps_queue |
| loading | value -2302102470656 makes trusted_ptr_ pointer be out of bounds | 3 | bpf_check_cfg; call_instance; init_func_state |
| loading | value -360777252864 makes ptr_ pointer be out of bounds | 3 | bpf_get_stack_raw_tp; bpf_get_stackid_raw_tp; bpf_perf_event_output_raw_tp |
| loading | value -68719476736 makes mem pointer be out of bounds | 3 | pcpu_block_refresh_hint; sk_msg_clone; sk_msg_return |
| loading | R0 invalid mem access 'trusted_ptr_or_null_' | 2 | cgroup_finalize_control; cgroup_lock_and_drain_offline |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 2 | chip_data_update; free_moved_vector |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22e00; 0x1ff) | 2 | get_perf_callchain; put_callchain_entry |
| loading | R0 is ptr_task_struct invalid variable offset: off=2020, var_off=(0x0; 0xff) | 2 | perf_swevent_put_recursion_context; perf_trace_run_bpf_submit |
| loading | R0 pointer += pointer prohibited | 2 | inode_bit_waitqueue; vmap_node_shrink_count |
| loading | R1 invalid mem access 'mem_or_null' | 2 | bpf_task_work_cancel_and_free; gen_kill_estimator |
| loading | R1 invalid mem access 'untrusted_btf_func' | 2 | posix_cpu_timer_wait_running; tcp_undo_cwnd_reduction |
| loading | R1 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 2 | set_pte_vaddr; spurious_kernel_fault |
| loading | R1 is ptr_device invalid negative access: off=-144 | 2 | part_partition_show; part_ro_show |
| loading | R1 is ptr_device invalid negative access: off=-24 | 2 | match_dev_by_label; match_dev_by_uuid |
| loading | R1 is ptr_device invalid negative access: off=-48 | 2 | fw_devlink_dev_sync_state; fw_devlink_no_driver |
| loading | R1 is ptr_device invalid negative access: off=-968 | 2 | net_get_ownership; net_namespace |
| loading | R1 is ptr_hlist_node invalid negative access: off=-152 | 2 | __dentry_kill; d_splice_alias_ops |
| loading | R1 is ptr_inode invalid negative access: off=-142 | 2 | ext4_fill_raw_inode; ext4_symlink |
| loading | R1 is ptr_irq_domain invalid variable offset: off=176, var_off=(0x0; 0x7fffffff8) | 2 | irq_domain_pop_irq; irq_domain_push_irq |
| loading | R1 is ptr_list_head invalid negative access: off=-15 | 2 | __kmem_cache_shrink; __kmem_cache_shutdown |
| loading | R1 is ptr_list_head invalid negative access: off=-40 | 2 | register_trigger; show_one_workqueue |
| loading | R1 is ptr_ns_common invalid negative access: off=-64 | 2 | pidns_owner; userns_owner |
| loading | R1 is ptr_pglist_data invalid variable offset: off=96, var_off=(0x0; 0xfc0) | 2 | dec_zone_page_state; inc_zone_page_state |
| loading | R1 is ptr_rb_node invalid negative access: off=-16 | 2 | free_vmap_area_rb_augment_cb_propagate; free_vmap_area_rb_augment_cb_rotate |
| loading | R1 is ptr_rb_node invalid negative access: off=-32 | 2 | __anon_vma_interval_tree_augment_rotate; anon_vma_interval_tree_iter_first |
| loading | R1 is ptr_wait_queue_entry invalid negative access: off=-8 | 2 | ep_poll_callback; pollwake |
| loading | R1 must be a known constant | 2 | bpf_obj_new_impl; bpf_percpu_obj_new_impl |
| loading | R1 pointer arithmetic with <<= operator prohibited | 2 | bit_waitqueue; rbm_show |
| loading | R12 is ptr_inode invalid negative access: off=-144 | 2 | __ext4_find_entry; ext4_fileattr_set |
| loading | R12 is ptr_list_head invalid negative access: off=-24 | 2 | decay_va_pool_node; plist_add |
| loading | R12 is ptr_ubuf_info invalid negative access: off=-16 | 2 | msg_zerocopy_put_abort; tcp_sendmsg_locked |
| loading | R12 max value is outside of the allowed memory range | 2 | acpi_ps_get_arg; uuid_string |
| loading | R2 !read_ok | 2 | hash_cands; posixtimer_get_target |
| loading | R2 invalid mem access 'untrusted_btf_func_or_null' | 2 | tcp_send_synack; tcp_write_xmit |
| loading | R2 is ptr_bpf_array invalid variable offset: off=352, var_off=(0x0; 0x7fffffff8) | 2 | bpf_percpu_array_copy; bpf_percpu_array_update |
| loading | R2 is ptr_device_driver invalid negative access: off=-32 | 2 | auxiliary_bus_shutdown; platform_remove |
| loading | R2 is ptr_device_driver invalid negative access: off=-40 | 2 | acpi_bus_match; auxiliary_bus_remove |
| loading | R2 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | dev_add_physical_location; ged_probe |
| loading | R2 is ptr_inode invalid negative access: off=-218 | 2 | ext4_ext_correct_indexes; ext4_split_extent_at |
| loading | R2 is ptr_inode invalid negative access: off=-32 | 2 | ovl_cache_put; ovl_dir_release |
| loading | R2 is ptr_inode invalid negative access: off=-52 | 2 | __track_inode; __track_range |
| loading | R2 is ptr_list_head invalid negative access: off=-40 | 2 | cgroup_task_free; flow_indr_dev_setup_offload |
| loading | R2 is ptr_list_head invalid negative access: off=-860 | 2 | current_is_single_threaded; task_will_free_mem |
| loading | R2 is ptr_nlattr invalid variable offset: off=-1, var_off=(0x0; 0xffff) | 2 | fib_metrics_match; ip_fib_metrics_init |
| loading | R2 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 2 | page_pool_alloc_netmems; page_pool_update_nid |
| loading | R2 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 2 | pid_vnr; put_pid |
| loading | R2 is ptr_sock invalid negative access: off=-56 | 2 | udp_get_next; udp_seq_next |
| loading | R2 is ptr_sock invalid variable offset: off=48, var_off=(0x0; 0xffffffffffffffff) | 2 | netlink_insert; netlink_release |
| loading | R2 is ptr_sock_reuseport invalid variable offset: off=48, var_off=(0x0; 0x7fff8) | 2 | reuseport_add_sock; reuseport_resurrect |
| loading | R2 is ptr_task_struct invalid variable offset: off=2378, var_off=(0x0; 0x7fff8) | 2 | x86_fsbase_read_task; x86_gsbase_read_task |
| loading | R2 pointer ^= pointer prohibited | 2 | __insert_inode_hash; inode_insert5 |
| loading | R2 pointer arithmetic with >>= operator prohibited | 2 | slow_virt_to_phys; workingset_test_recent |
| loading | R2 tried to subtract pointer from scalar | 2 | sched_init_dl_servers; tsc_store_and_check_tsc_adjust |
| loading | R3 invalid mem access 'untrusted_btf_func' | 2 | tcp_try_keep_open; tcp_try_to_open |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | sched_balance_rq; smp_call_function_many_cond |
| loading | R3 is ptr_bpf_array invalid variable offset: off=352, var_off=(0x0; 0x7fffffff8) | 2 | percpu_array_map_lookup_elem; percpu_array_map_seq_show_elem |
| loading | R3 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 2 | bpf_add_kfunc_desc; check_subprogs |
| loading | R3 is ptr_cgroup_subsys_state invalid negative access: off=-32 | 2 | cgroup_attach_task_all; task_cgroup_from_root |
| loading | R3 is ptr_cpudl invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | cpudl_clear; cpudl_set |
| loading | R3 is ptr_dma_block invalid variable offset: off=0, var_off=(0x0; 0xfffffff8) | 2 | dma_pool_alloc; dma_pool_free |
| loading | R3 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 2 | filemap_get_folios_dirty; find_lock_entries |
| loading | R3 is ptr_hlist_node invalid negative access: off=-24 | 2 | ping_get_next; raw_get_next |
| loading | R3 is ptr_list_head invalid negative access: off=-56 | 2 | replace_chunk; sched_rq_cmp |
| loading | R3 is ptr_mmu_gather_batch invalid variable offset: off=16, var_off=(0x0; 0x7fffffff8) | 2 | __tlb_remove_folio_pages_size; __tlb_remove_page_size |
| loading | R3 is ptr_module invalid negative access: off=-12 | 2 | __module_address; register_kprobe |
| loading | R3 is ptr_request_queue invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | blk_queue_flag_clear; blk_queue_flag_set |
| loading | R3 is ptr_xa_node invalid variable offset: off=40, var_off=(0x0; 0x7f8) | 2 | __xas_next; __xas_prev |
| loading | R3 min value is negative, either use unsigned or 'var &= const' | 2 | btf_show_start_type; ebpfos_ptview_read_native |
| loading | R3 pointer += pointer prohibited | 2 | make_visible; resume_singlestep |
| loading | R3 pointer \|= pointer prohibited | 2 | __perf_event_task_sched_out; print_unknown_bootoptions |
| loading | R3 unbounded memory access, use 'var &= const' or 'if (var < const)' | 2 | bpf_probe_read_kernel; native_kop_uaccess_recovery |
| loading | R4 !read_ok | 2 | ext4_xattr_value_same; verify_reserved_gdb |
| loading | R4 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 2 | filemap_get_folios_tag; find_get_entries |
| loading | R4 is ptr_inode invalid negative access: off=-656 | 2 | balance_dirty_pages_ratelimited_flags; force_page_cache_ra |
| loading | R4 is ptr_list_head invalid negative access: off=-8 | 2 | __pause_named_trigger; change_napi_defer_hard_irqs |
| loading | R4 is ptr_x86_topology_system invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 2 | topology_get_logical_id; topology_unit_count |
| loading | R5 bitwise operator &= on pointer prohibited | 2 | arch_invalidate_pmem; clflush_cache_range |
| loading | R5 is ptr_acpi_lpat invalid negative access: off=-8 | 2 | acpi_lpat_raw_to_temp; acpi_lpat_temp_to_raw |
| loading | R5 is ptr_inode invalid negative access: off=-48 | 2 | proc_reg_read; proc_reg_write |
| loading | R5 min value is negative, either use unsigned index or do a if (index >=0) check. | 2 | ipc_kht_remove; udp_gro_receive |
| loading | R5 pointer arithmetic with <<= operator prohibited | 2 | out_of_line_wait_on_bit; out_of_line_wait_on_bit_lock |
| loading | R6 invalid mem access 'untrusted_btf_func' | 2 | tcp_rcv_fastopen_synack; tcp_sacktag_walk |
| loading | R6 is ptr_bpf_map invalid variable offset: off=336, var_off=(0x0; 0x7fffffff8) | 2 | bpf_fd_reuseport_array_update_elem; reuseport_array_delete_elem |
| loading | R6 is ptr_callback_head invalid negative access: off=-32 | 2 | neigh_hash_free_rcu; rcu_free_pool |
| loading | R6 is ptr_device invalid negative access: off=-64 | 2 | pci_device_probe; pci_device_remove |
| loading | R6 is ptr_device invalid negative access: off=-8 | 2 | attribute_container_add_attrs; attribute_container_remove_attrs |
| loading | R6 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | pnpacpi_disable_resources; pnpacpi_set_resources |
| loading | R6 is ptr_inode invalid negative access: off=-218 | 2 | ext4_ext_try_to_merge; ext4_split_convert_extents |
| loading | R6 is ptr_inode invalid negative access: off=-48 | 2 | proc_get_inode; proc_setattr |
| loading | R6 is ptr_list_head invalid negative access: off=-136 | 2 | flush_workqueue_prep_pwqs; tty_lookup_driver |
| loading | R6 is ptr_list_head invalid negative access: off=-16 | 2 | __aa_lookupn_ns; fsnotify_unmount_inodes |
| loading | R6 is ptr_lruvec invalid negative access: off=-64 | 2 | folio_batch_move_lru; workingset_age_nonresident |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-24 | 2 | var_wake_function; wake_bit_function |
| loading | R6 is ptr_work_struct invalid negative access: off=-16 | 2 | blk_mq_requeue_work; ext4_end_io_rsv_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-24 | 2 | acpi_os_map_remove; async_run_entry_fn |
| loading | R6 max value is outside of the allowed memory range | 2 | ext4_insert_dentry; irq_affinity_setup |
| loading | R7 invalid mem access 'untrusted_btf_func' | 2 | tcp_ld_RTO_revert; tcp_newreno_mark_lost |
| loading | R7 is ptr_inode invalid negative access: off=-160 | 2 | ext4_xattr_block_find; ext4_xattr_get_block |
| loading | R7 is ptr_inode invalid negative access: off=-218 | 2 | ext4_ext_insert_extent; ext4_find_extent |
| loading | R7 is ptr_inode invalid negative access: off=-40 | 2 | ext4_dio_write_end_io; proc_sys_open |
| loading | R7 is ptr_inode invalid negative access: off=-56 | 2 | ext4_fc_track_template; proc_map_files_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-64 | 2 | proc_fd_instantiate; proc_fdinfo_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-72 | 2 | proc_fdinfo_permission; proc_tid_comm_permission |
| loading | R7 is ptr_work_struct invalid negative access: off=-8 | 2 | cgroup_pidlist_destroy_work_fn; sync_rcu_do_polled_gp |
| loading | R7 min value is negative, either use unsigned index or do a if (index >=0) check. | 2 | bitmap_parse; unit_free_rcu |
| loading | R8 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 2 | __init_extra_mapping; vmemmap_pgd_populate |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-16 | 2 | software_node_notify; software_node_notify_remove |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | acpi_dma_get_range; acpi_pci_bridge_d3 |
| loading | R8 is ptr_inode invalid negative access: off=-40 | 2 | proc_sys_lookup; proc_sys_permission |
| loading | R8 is ptr_list_head invalid negative access: off=-768 | 2 | blk_mq_alloc_sched_res_batch; blk_mq_free_sched_res_batch |
| loading | R8 is ptr_work_struct invalid negative access: off=-64 | 2 | bpf_map_free_deferred; vmpressure_work_fn |
| loading | R8 pointer &= pointer prohibited | 2 | ebpfos_ptview_overlap; process_scheduled_works |
| loading | R9 invalid mem access 'mem_or_null' | 2 | acpi_ex_convert_to_string; ext4_process_orphan |
| loading | R9 is ptr_ebpfos_rule_decision invalid negative access: off=-8 | 2 | ebpfos_rule_operations; ebpfos_rule_task_table |
| loading | R9 is ptr_hlist_nulls_node invalid negative access: off=-24 | 2 | __inet_lookup_listener; inet_lhash2_lookup |
| loading | R9 is ptr_inode invalid negative access: off=-40 | 2 | proc_sys_getattr; proc_sys_poll |
| loading | R9 is ptr_inode invalid negative access: off=-72 | 2 | map_files_d_revalidate; proc_task_getattr |
| loading | R9 is ptr_list_head invalid negative access: off=-104 | 2 | drop_pagecache_sb; evict_inodes |
| loading | R9 is ptr_list_head invalid negative access: off=-136 | 2 | destroy_workqueue; wq_adjust_max_active |
| loading | R9 is ptr_list_head invalid negative access: off=-176 | 2 | __writeback_inodes_wb; writeback_sb_inodes |
| loading | R9 is ptr_list_head invalid negative access: off=-288 | 2 | find_lock_task_mm; try_to_set_owner |
| loading | R9 is ptr_list_head invalid negative access: off=-56 | 2 | deliver_ptype_list_skb; seccomp_notify_detach |
| loading | R9 is ptr_list_head invalid negative access: off=-64 | 2 | blk_flush_complete_seq; clocksource_watchdog |
| loading | R9 pointer += pointer prohibited | 2 | bpf_selem_unlink_nofail; pgdat_balanced |
| loading | access beyond struct bpf_map at off 416 size 4 | 2 | sock_hash_free; sock_map_remove_links |
| loading | access beyond struct fwnode_handle at off 1096 size 8 | 2 | acpi_bind_one; acpi_unbind_one |
| loading | access beyond struct hlist_bl_node at off 16 size 4 | 2 | __entry_find; mb_cache_entry_get |
| loading | access beyond struct hlist_node at off 96 size 4 | 2 | bpf_iter_unix_batch; netlink_broadcast_filtered |
| loading | access beyond struct kobject at off 64 size 8 | 2 | elv_attr_show; elv_attr_store |
| loading | access beyond struct page at off 112 size 4 | 2 | folio_add_file_rmap_ptes; folio_remove_rmap_ptes |
| loading | access beyond struct raw_spinlock at off 0 size 8 | 2 | perf_event_exec; perf_event_exit_task_context |
| loading | access beyond struct sock at off 956 size 4 | 2 | __inet_csk_reqsk_queue_drop; inet_csk_reqsk_queue_hash_add |
| loading | access beyond the end of member state (mend:4) in struct module with off 0 size 8 | 2 | param_attr_show; param_attr_store |
| loading | arg#0 has pointer tag, but is not a pointer type | 2 | release_pages; rtc_tm_to_ktime |
| loading | arg#0 pointer type STRUCT fpstate must point to scalar, or struct with scalar | 2 | fpregs_lock_and_load; switch_fpu_return |
| loading | arg#0 reference type('STRUCT console') is ambiguous | 2 | nbcon_kthread_func; try_enable_preferred_console |
| loading | arg#1 has pointer tag, but is not a pointer type | 2 | ethtool_check_max_channel; zero_fill_bio_iter |
| loading | arg#1 pointer type STRUCT msi_msg must point to scalar, or struct with scalar | 2 | ioapic_configure_entry; msi_domain_set_affinity |
| loading | cannot access ptr member head with moff 0 in struct tty_bufhead with off 0 size 4 | 2 | tty_buffer_flush; uart_startup |
| loading | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | 2 | __d_add; d_add |
| loading | cannot access ptr member module with moff 0 in struct (anon) with off 0 size 4 | 2 | trace_event_dyn_put_ref; trace_event_dyn_try_get_ref |
| loading | cannot access ptr member next with moff 0 in struct (anon) with off 0 size 4 | 2 | kauditd_send_queue; kobject_uevent_net_broadcast |
| loading | dereference of modified mem_or_null ptr R1 off=1 disallowed | 2 | bpf_strchrnul; bpf_strrchr |
| loading | invalid access to memory, mem_size=1 off=0 size=4 | 2 | ebpfos_kop_rdfsbase32_emit_x86; ebpfos_kop_return_address0_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=11 size=4 | 2 | percpu_area_store16_emit; percpu_store16_emit |
| loading | invalid access to memory, mem_size=1 off=12 size=4 | 2 | percpu_area_store32_emit; percpu_store32_emit |
| loading | invalid access to memory, mem_size=1 off=15 size=4 | 2 | percpu_area_store64_emit; percpu_store64_emit |
| loading | invalid access to memory, mem_size=1 off=3 size=4 | 2 | ebpfos_kop_percpu_area_read32_emit_x86; ebpfos_kop_percpu_read32_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=9 size=4 | 2 | percpu_area_store8_emit; percpu_store8_emit |
| loading | invalid access to memory, mem_size=10 off=10 size=1 | 2 | acpi_ex_convert_to_object_type_string; acpi_ex_do_concatenate |
| loading | invalid access to memory, mem_size=10 off=10 size=2 | 2 | arg_track_eq; verbose_arg_track |
| loading | invalid access to memory, mem_size=12 off=16 size=4 | 2 | btf_enum_show; btf_func_proto_log |
| loading | invalid access to memory, mem_size=136 off=152 size=1 | 2 | ipv4_confirm_neigh; ipv4_neigh_lookup |
| loading | invalid access to memory, mem_size=16 off=16 size=4 | 2 | __sock_cmsg_send; rb_validate_buffer |
| loading | invalid access to memory, mem_size=16 off=24 size=8 | 2 | match_token; tag_mounts |
| loading | invalid access to memory, mem_size=20 off=20 size=1 | 2 | ip_mc_msfilter; tcp_parse_mss_option |
| loading | invalid access to memory, mem_size=20 off=20 size=4 | 2 | tcp_gro_receive; tcp_validate_incoming |
| loading | invalid access to memory, mem_size=200 off=208 size=8 | 2 | inet_csk_route_child_sock; inet_csk_route_req |
| loading | invalid access to memory, mem_size=2096 off=2096 size=8 | 2 | pfn_range_is_mapped; reserve_initrd |
| loading | invalid access to memory, mem_size=24 off=40 size=8 | 2 | update_protect_slice; wakeup_preempt_fair |
| loading | invalid access to memory, mem_size=24 off=48 size=8 | 2 | entity_lag; reweight_task_fair |
| loading | invalid access to memory, mem_size=256 off=264 size=1 | 2 | kprobe_trace_func; kretprobe_trace_func |
| loading | invalid access to memory, mem_size=2624 off=2640 size=4 | 2 | __e820__range_update; _e820__mapped_any |
| loading | invalid access to memory, mem_size=32 off=32 size=4 | 2 | compute_scc_callchain; copy_map_value |
| loading | invalid access to memory, mem_size=40 off=40 size=1 | 2 | linked_regs_pack; xdpf_clone |
| loading | invalid access to memory, mem_size=40 off=40 size=8 | 2 | iov_iter_alignment_iovec; iov_npages |
| loading | invalid access to memory, mem_size=48 off=48 size=8 | 2 | __reuseport_detach_sock; reuseport_detach_sock |
| loading | invalid access to memory, mem_size=536 off=-104 size=8 | 2 | shmem_inode_acct_blocks; shmem_inode_unacct_blocks |
| loading | invalid access to memory, mem_size=536 off=-16 size=8 | 2 | ovl_dir_reset; ovl_inode_version_get |
| loading | invalid access to memory, mem_size=536 off=-160 size=8 | 2 | ext4_inode_is_fast_symlink; ext4_xattr_get |
| loading | invalid access to memory, mem_size=536 off=-32 size=8 | 2 | __ext4_ext_dirty; ext4_swap_extents |
| loading | invalid access to memory, mem_size=536 off=-72 size=8 | 2 | proc_fd_permission; proc_pid_permission |
| loading | invalid access to memory, mem_size=536 off=696 size=2 | 2 | ext4_get_max_inline_size; get_max_inline_xattr_value_size |
| loading | invalid access to memory, mem_size=536 off=698 size=2 | 2 | ext4_read_inline_link; ext4_write_inline_data |
| loading | invalid access to memory, mem_size=536 off=856 size=8 | 2 | ext4_xattr_block_csum; ext4_xattr_block_csum_set |
| loading | invalid access to memory, mem_size=64 off=216 size=8 | 2 | virtqueue_map_page_attrs; virtqueue_unmap_page_attrs |
| loading | invalid access to memory, mem_size=64 off=248 size=8 | 2 | blk_mq_alloc_request_hctx; call_rcu_tasks |
| loading | invalid access to memory, mem_size=64 off=72 size=8 | 2 | pcpu_setup_first_chunk; setup_pebs_adaptive_sample_data |
| loading | invalid access to memory, mem_size=7 off=7 size=1 | 2 | pnpacpi_parse_irq_option; process_sysctl_arg |
| loading | invalid access to memory, mem_size=728 off=1512 size=4 | 2 | sock_set_timestamping; tcp_stream_memory_free |
| loading | invalid access to memory, mem_size=728 off=1600 size=4 | 2 | tcp_data_ready; tcp_send_ack |
| loading | invalid access to memory, mem_size=728 off=728 size=8 | 2 | netlink_has_listeners; sk_psock_verdict_data_ready |
| loading | invalid access to memory, mem_size=728 off=736 size=4 | 2 | netlink_unicast; tcp_get_metrics |
| loading | invalid access to memory, mem_size=80 off=96 size=8 | 2 | audit_tree_match; bpf_tracing_link_fill_link_info |
| loading | invalid access to memory, mem_size=9216 off=9233 size=1 | 2 | IO_APIC_get_PCI_irq_vector; find_isa_irq_apic |
| loading | invalid access to memory, mem_size=96 off=96 size=1 | 2 | bpf_prog_kop_requirements; ebpfos_kop_native_argument6_emit_x86 |
| loading | invalid func unknown#2216 | 2 | ethtool_get_settings; ptrace_readdata |
| loading | invalid func unknown#3120 | 2 | bpf_copy_to_user; bpf_iter_link_fill_link_info |
| loading | invalid func unknown#456 | 2 | alloc_bulk; bpf_mem_alloc_init |
| loading | invalid read from stack R1 off=0 size=8 | 2 | __filemap_fdatawait_range; filemap_splice_read |
| loading | invalid read from stack R6 off=0 size=1 | 2 | console_setup; perf_event_text_poke_output |
| loading | kernel function save_fpregs_to_fpstate args#0 expected pointer to STRUCT fpu but R1 has a pointer to STRUCT task_struct | 2 | __switch_to; kernel_fpu_begin_mask |
| loading | math between ptr_or_null_ pointer and 7046029254386353131 is not allowed | 2 | __initstub__kmod_ucount__191_362_user_namespace_sysctl_init4; user_namespace_sysctl_init |
| loading | math between rdonly_mem pointer and 7046029254386353131 is not allowed | 2 | kernfs_fop_open; kernfs_fop_release |
| loading | math between rdonly_mem pointer and 8224014511697361600 is not allowed | 2 | block_invalidate_folio; jbd2_journal_invalidate_folio |
| loading | mem_or_null pointer offset -9223372036854775808 is not allowed | 2 | get_kthread_comm; seccomp_names_from_actions_logged |
| loading | recursive call from __btf_same_scalar_layout() to __btf_same_scalar_layout() | 2 | __btf_same_scalar_layout; btf_same_scalar_layout |
| loading | recursive call from __skb_splice_bits() to __skb_splice_bits() | 2 | __skb_splice_bits; skb_splice_bits |
| loading | recursive call from bpf_core_match_member() to bpf_core_match_member() | 2 | bpf_core_calc_relo_insn; bpf_core_match_member |
| loading | recursive call from cell_layout() to cell_layout() | 2 | cell_layout; process_kf_arg_ptr_to_btf_id |
| loading | recursive call from cell_layout.12741() to cell_layout.12741() | 2 | bpf_operations_update; cell_layout.12741 |
| loading | recursive call from eventfs_set_attrs() to eventfs_set_attrs() | 2 | eventfs_remount; eventfs_set_attrs |
| loading | recursive call from operations_fields() to operations_fields() | 2 | operations_alloc; operations_fields |
| loading | recursive call from parse_probe_arg() to parse_probe_arg() | 2 | parse_probe_arg; traceprobe_parse_probe_arg |
| loading | sleepable global function __copy_siginfo_from_user() called in non-sleepable prog | 2 | __x64_sys_rt_sigqueueinfo; __x64_sys_rt_tgsigqueueinfo |
| loading | sleepable global function __get_old_timespec32() called in non-sleepable prog | 2 | get_old_itimerspec32; get_old_timespec32 |
| loading | sleepable global function __sys_bpf() called in non-sleepable prog | 2 | __x64_sys_bpf; bpf_sys_bpf |
| loading | sleepable global function aa_simple_write_to_buffer() called in non-sleepable prog | 2 | policy_update; profile_remove |
| loading | sleepable global function copy_mnt_id_req() called in non-sleepable prog | 2 | __x64_sys_listmount; __x64_sys_statmount |
| loading | sleepable global function copy_msghdr_from_user() called in non-sleepable prog | 2 | ___sys_recvmsg; ___sys_sendmsg |
| loading | sleepable global function copy_uabi_to_xstate() called in non-sleepable prog | 2 | copy_sigframe_from_user_to_xstate; copy_uabi_from_kernel_to_xstate |
| loading | sleepable global function do_futimesat() called in non-sleepable prog | 2 | __x64_sys_futimesat; __x64_sys_utimes |
| loading | sleepable global function do_readlinkat() called in non-sleepable prog | 2 | __x64_sys_readlink; __x64_sys_readlinkat |
| loading | sleepable global function do_sched_setscheduler() called in non-sleepable prog | 2 | __x64_sys_sched_setparam; __x64_sys_sched_setscheduler |
| loading | sleepable global function do_seccomp() called in non-sleepable prog | 2 | __x64_sys_seccomp; prctl_set_seccomp |
| loading | sleepable global function do_sys_openat2() called in non-sleepable prog | 2 | __x64_sys_creat; do_sys_open |
| loading | sleepable global function do_sys_poll() called in non-sleepable prog | 2 | __x64_sys_poll; do_restart_poll |
| loading | sleepable global function ethtool_get_any_eeprom() called in non-sleepable prog | 2 | ethtool_get_eeprom; ethtool_get_module_eeprom |
| loading | sleepable global function ethtool_rxnfc_copy_from_user() called in non-sleepable prog | 2 | ethtool_get_rxrings; ethtool_rxnfc_copy_struct |
| loading | sleepable global function futex2_setup_timeout() called in non-sleepable prog | 2 | __x64_sys_futex_wait; __x64_sys_futex_waitv |
| loading | sleepable global function kfifo_copy_from_user() called in non-sleepable prog | 2 | __kfifo_from_user; __kfifo_from_user_r |
| loading | sleepable global function policy_update() called in non-sleepable prog | 2 | profile_load; profile_replace |
| loading | sleepable global function simple_attr_write_xsigned() called in non-sleepable prog | 2 | simple_attr_write; simple_attr_write_signed |
| loading | sleepable global function vfs_open_tree() called in non-sleepable prog | 2 | __x64_sys_open_tree; __x64_sys_open_tree_attr |
| loading | value -1152921504606846976 makes trusted_ptr_or_null_ pointer be out of bounds | 2 | ovl_dentry_clear_flag; ovl_dentry_set_flag |
| loading | value -17179869184 makes mem_or_null pointer be out of bounds | 2 | gup_fast_pud_leaf; kmem_cache_free_bulk |
| loading | value -2302102470656 makes trusted_ptr_or_null_ pointer be out of bounds | 2 | bpf_mark_subprog_exc_cb; sort_subprogs_topo |
| loading | value -8589934592 makes rdonly_mem pointer be out of bounds | 2 | ext4_fc_mark_ineligible; neigh_proc_update |
| loading | Global function bpf_trace_run12() with 13 > 5 args. Buggy compiler. | 1 | bpf_trace_run12 |
| loading | Global function format_decode() return value not void or scalar. Only those are supported. | 1 | format_decode |
| loading | Global function next_tgid() return value not void or scalar. Only those are supported. | 1 | next_tgid |
| loading | Global function rtnl_fill_ifinfo() with 13 > 5 args. Buggy compiler. | 1 | rtnl_fill_ifinfo |
| loading | R0 invalid mem access 'rdonly_mem_or_null' | 1 | copy_view_bytes |
| loading | R0 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | ovl_lookup_layer |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpus_share_smt |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22000; 0x1ff8) | 1 | folio_mark_accessed |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=20482, var_off=(0x0; 0xfff8) | 1 | perf_arch_instruction_pointer |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | ebpfos_ptview_irq_exit |
| loading | R0 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0xff) | 1 | acpi_get_ioapic_id |
| loading | R0 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_obj_stack_push |
| loading | R0 is ptr_bio invalid negative access: off=-24 | 1 | iomap_add_to_ioend |
| loading | R0 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move |
| loading | R0 is ptr_device invalid negative access: off=-176 | 1 | blk_lookup_devt |
| loading | R0 is ptr_inode invalid negative access: off=-48 | 1 | proc_reg_get_unmapped_area |
| loading | R0 is ptr_inode invalid negative access: off=-96 | 1 | ext4_orphan_cleanup |
| loading | R0 is ptr_list_head invalid negative access: off=-16 | 1 | __aa_find_or_create_ns |
| loading | R0 is ptr_list_head invalid negative access: off=-40 | 1 | cgroup_migrate_add_task |
| loading | R0 is ptr_list_head invalid negative access: off=-8 | 1 | find_module_all |
| loading | R0 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | bio_check_pages_dirty |
| loading | R0 is ptr_list_head invalid variable offset: off=32, var_off=(0x0; 0x1ffffffffffffff8) | 1 | pnp_possible_config |
| loading | R0 is ptr_lruvec invalid negative access: off=-64 | 1 | mlock_folio_batch |
| loading | R0 is ptr_map_range invalid variable offset: off=23, var_off=(0x0; 0xffffffff8) | 1 | split_mem_range |
| loading | R0 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_bind_sb_channel_queue |
| loading | R0 is ptr_rb_node invalid negative access: off=-32 | 1 | anon_vma_interval_tree_insert |
| loading | R0 is ptr_rb_node invalid negative access: off=-56 | 1 | vma_interval_tree_insert |
| loading | R0 is ptr_task_struct invalid variable offset: off=2020, var_off=(0x0; 0x7fffffff) | 1 | __perf_sw_event |
| loading | R0 is ptr_topo_scan invalid variable offset: off=36, var_off=(0x0; 0x3fffffffc) | 1 | topology_set_dom |
| loading | R0 min value is negative, either use unsigned index or do a if (index >=0) check. | 1 | do_split |
| loading | R0 pointer arithmetic on btf_func_or_null prohibited | 1 | bpf_jit_binary_pack_hdr |
| loading | R0 pointer \|= pointer prohibited | 1 | topa_alloc |
| loading | R1 bitwise operator &= on pointer prohibited | 1 | blk_rq_map_kern |
| loading | R1 cannot write into rdonly_untrusted_mem | 1 | d_same_name |
| loading | R1 invalid mem access 'btf_func' | 1 | virtnet_free_queues |
| loading | R1 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | skb_checksum_setup |
| loading | R1 is ptr_Qdisc invalid negative access: off=-8 | 1 | pfifo_fast_peek |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x17000; 0x7f8) | 1 | run_timer_softirq |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=40, var_off=(0x24800; 0x718) | 1 | workqueue_softirq_action |
| loading | R1 is ptr_acpi_resource invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | acpi_rs_get_aml_length |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=20, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_load_namespace |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=26, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_is_table_loaded |
| loading | R1 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0xff) | 1 | map_madt_entry |
| loading | R1 is ptr_acpi_walk_state invalid variable offset: off=864, var_off=(0x0; 0x7f8) | 1 | acpi_ds_eval_data_object_operands |
| loading | R1 is ptr_bio invalid negative access: off=-24 | 1 | iomap_split_ioend |
| loading | R1 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_find_and_get_req |
| loading | R1 is ptr_bpf_insn invalid negative access: off=-1 | 1 | detect_insn_reg_usage |
| loading | R1 is ptr_bpf_kfunc_desc_tab invalid negative access: off=-12 | 1 | bpf_jit_get_kop_payload |
| loading | R1 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move_to_free |
| loading | R1 is ptr_bpf_map invalid variable offset: off=0, var_off=(0x0; 0x3fffffff) | 1 | bpf_struct_ops_map_update_elem |
| loading | R1 is ptr_bpf_map invalid variable offset: off=352, var_off=(0x0; 0xffffffff0) | 1 | insn_array_update_elem |
| loading | R1 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x7; 0x1ffffffff8) | 1 | bpf_remove_insns |
| loading | R1 is ptr_bpf_reg_state invalid variable offset: off=92, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_graph_node |
| loading | R1 is ptr_bpf_stack_map invalid variable offset: off=360, var_off=(0x0; 0x7fffffff8) | 1 | bpf_stackmap_extract |
| loading | R1 is ptr_bpf_verifier_env invalid variable offset: off=3256, var_off=(0x0; 0x7fffffffff0) | 1 | bpf_optimize_bpf_loop |
| loading | R1 is ptr_btf_type invalid negative access: off=-4 | 1 | native_call_named_args |
| loading | R1 is ptr_callback_head invalid negative access: off=-16 | 1 | __bpf_tramp_image_put_rcu_tasks |
| loading | R1 is ptr_callback_head invalid negative access: off=-176 | 1 | sk_reuseport_prog_free_rcu |
| loading | R1 is ptr_callback_head invalid negative access: off=-24 | 1 | futex_ref_rcu |
| loading | R1 is ptr_callback_head invalid negative access: off=-4 | 1 | neigh_rcu_free_parms |
| loading | R1 is ptr_cgroup invalid variable offset: off=776, var_off=(0x0; 0x3fffffff8) | 1 | bpf_cgroup_ancestor |
| loading | R1 is ptr_ctl_table_set invalid negative access: off=-376 | 1 | net_ctl_permissions |
| loading | R1 is ptr_device invalid negative access: off=-168 | 1 | part_inflight_show |
| loading | R1 is ptr_device invalid negative access: off=-184 | 1 | part_size_show |
| loading | R1 is ptr_device invalid negative access: off=-192 | 1 | part_start_show |
| loading | R1 is ptr_device invalid negative access: off=-4 | 1 | cpu_is_hotpluggable |
| loading | R1 is ptr_device invalid negative access: off=-480 | 1 | operstate_show |
| loading | R1 is ptr_device invalid negative access: off=-492 | 1 | acpi_init_properties |
| loading | R1 is ptr_device_driver invalid negative access: off=-48 | 1 | auxiliary_bus_probe |
| loading | R1 is ptr_ebpfos_rule_decision invalid negative access: off=-8 | 1 | ebpfos_rule_task_choices |
| loading | R1 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_free_space |
| loading | R1 is ptr_file invalid negative access: off=-656 | 1 | loop_validate_file |
| loading | R1 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 1 | iomap_write_begin |
| loading | R1 is ptr_fsnotify_mark invalid negative access: off=-16 | 1 | audit_watch_free_mark |
| loading | R1 is ptr_hlist_node invalid negative access: off=-112 | 1 | __do_wait |
| loading | R1 is ptr_hlist_node invalid negative access: off=-32 | 1 | fsnotify_update_sb_watchers |
| loading | R1 is ptr_hlist_node invalid negative access: off=-328 | 1 | blk_mq_hctx_notify_online |
| loading | R1 is ptr_hlist_node invalid negative access: off=-80 | 1 | show_cons_active |
| loading | R1 is ptr_hlist_nulls_node invalid negative access: off=-64 | 1 | __inet_check_established |
| loading | R1 is ptr_hlist_nulls_node invalid variable offset: off=48, var_off=(0x0; 0xfffffff8) | 1 | htab_of_map_free |
| loading | R1 is ptr_hrtimer invalid negative access: off=-1808 | 1 | tcp_pace_kick |
| loading | R1 is ptr_inode invalid negative access: off=-104 | 1 | sockfs_setattr |
| loading | R1 is ptr_inode invalid negative access: off=-143 | 1 | ext4_change_inode_journal_flag |
| loading | R1 is ptr_inode invalid negative access: off=-168 | 1 | ext4_destroy_inline_data_nolock |
| loading | R1 is ptr_inode invalid negative access: off=-172 | 1 | ext4_flex_group_add |
| loading | R1 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_get_redirect |
| loading | R1 is ptr_inode invalid negative access: off=-624 | 1 | bdev_file_open_by_path |
| loading | R1 is ptr_inode invalid negative access: off=-64 | 1 | proc_fd_link |
| loading | R1 is ptr_inode invalid negative access: off=-648 | 1 | loop_update_limits |
| loading | R1 is ptr_irq_affinity_notify invalid negative access: off=-392 | 1 | netif_napi_irq_notify |
| loading | R1 is ptr_irq_work invalid negative access: off=-120 | 1 | rto_push_irq_work_func |
| loading | R1 is ptr_irq_work invalid negative access: off=-16 | 1 | bpf_mem_refill |
| loading | R1 is ptr_irq_work invalid negative access: off=-24 | 1 | bpf_task_work_irq |
| loading | R1 is ptr_irq_work invalid negative access: off=-8 | 1 | free_deferred_objects |
| loading | R1 is ptr_kiocb invalid negative access: off=-8 | 1 | lo_rw_aio_complete |
| loading | R1 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_lookup |
| loading | R1 is ptr_kobject invalid negative access: off=-100 | 1 | pci_dev_attrs_are_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-1216 | 1 | netdev_phys_is_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-8 | 1 | wq_sysfs_is_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-86 | 1 | pcie_dev_attrs_are_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-95 | 1 | pci_bridge_attrs_are_visible |
| loading | R1 is ptr_kthread_work invalid negative access: off=-8 | 1 | wait_rcu_exp_gp |
| loading | R1 is ptr_list_head invalid negative access: off=-112 | 1 | blk_mq_alloc_and_init_hctx |
| loading | R1 is ptr_list_head invalid negative access: off=-208 | 1 | netif_close_many |
| loading | R1 is ptr_list_head invalid negative access: off=-36 | 1 | bpf_iter_kmem_cache_next |
| loading | R1 is ptr_list_head invalid negative access: off=-64 | 1 | clocksource_select_watchdog |
| loading | R1 is ptr_list_head invalid negative access: off=-72 | 1 | mmb_sync |
| loading | R1 is ptr_list_head invalid negative access: off=-836 | 1 | dequeue_pushable_task |
| loading | R1 is ptr_list_head invalid negative access: off=-860 | 1 | mm_update_next_owner |
| loading | R1 is ptr_list_head invalid negative access: off=-892 | 1 | pull_rt_task |
| loading | R1 is ptr_llist_node invalid negative access: off=-272 | 1 | fqdir_free_fn |
| loading | R1 is ptr_llist_node invalid negative access: off=-8 | 1 | rcu_sr_normal_gp_cleanup_work |
| loading | R1 is ptr_mem_cgroup invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | __memcg_memory_event |
| loading | R1 is ptr_module_param_attrs invalid variable offset: off=112, var_off=(0x0; 0x3fffffffc0) | 1 | add_sysfs_param |
| loading | R1 is ptr_napi_struct invalid negative access: off=-8 | 1 | virtnet_poll |
| loading | R1 is ptr_napi_struct invalid negative access: off=-96 | 1 | process_backlog |
| loading | R1 is ptr_netlink_policy_dump_state invalid negative access: off=-8 | 1 | netlink_policy_dump_get_policy_idx |
| loading | R1 is ptr_nlattr invalid variable offset: off=0, var_off=(0x0; 0x1fffc) | 1 | nla_find |
| loading | R1 is ptr_ns_common invalid negative access: off=-32 | 1 | ipcns_owner |
| loading | R1 is ptr_ns_common invalid negative access: off=-56 | 1 | utsns_owner |
| loading | R1 is ptr_ns_common invalid negative access: off=-88 | 1 | netns_owner |
| loading | R1 is ptr_pglist_data invalid negative access: off=-64 | 1 | __account_obj_stock |
| loading | R1 is ptr_pid invalid variable offset: off=128, var_off=(0x0; 0xffffffff0) | 1 | propagate_has_child_subreaper |
| loading | R1 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | pid_nr_ns |
| loading | R1 is ptr_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | x86_pmu_event_init |
| loading | R1 is ptr_rb_node invalid negative access: off=-104 | 1 | elv_rb_find |
| loading | R1 is ptr_rb_node invalid negative access: off=-136 | 1 | vma_interval_tree_augment_rotate |
| loading | R1 is ptr_rb_node invalid negative access: off=-56 | 1 | vma_interval_tree_iter_first |
| loading | R1 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_earliest_pushable_dl_task |
| loading | R1 is ptr_sched_group invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | sched_balance_find_dst_cpu |
| loading | R1 is ptr_sk_msg invalid variable offset: off=32, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_alloc |
| loading | R1 is ptr_smp_text_poke_loc invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | smp_text_poke_int3_handler |
| loading | R1 is ptr_sock invalid variable offset: off=64, var_off=(0x0; 0x1ffffff8) | 1 | sock_enable_timestamp |
| loading | R1 is ptr_sock_reuseport invalid variable offset: off=48, var_off=(0x0; 0xfffffffffffffff8) | 1 | reuseport_stop_listen_sock |
| loading | R1 is ptr_swevent_hlist invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | perf_swevent_add |
| loading | R1 is ptr_timer_base invalid variable offset: off=112, var_off=(0x0; 0x7fffffff8) | 1 | enqueue_timer |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_consume |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_peek |
| loading | R1 is ptr_trace_buffer_desc invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | ring_buffer_desc |
| loading | R1 is ptr_wait_queue_entry invalid negative access: off=-672 | 1 | unix_dgram_peer_wake_relay |
| loading | R1 is ptr_work_struct invalid negative access: off=-16 | 1 | purge_vmap_node |
| loading | R1 is ptr_work_struct invalid negative access: off=-176 | 1 | bpf_prog_put_deferred |
| loading | R1 is ptr_work_struct invalid negative access: off=-32 | 1 | prog_array_map_clear_deferred |
| loading | R1 is ptr_work_struct invalid negative access: off=-48 | 1 | mb_cache_shrink_worker |
| loading | R1 is ptr_work_struct invalid negative access: off=-64 | 1 | iomap_dio_complete_work |
| loading | R1 is ptr_work_struct invalid negative access: off=-8 | 1 | check_lifetime |
| loading | R1 is ptr_work_struct invalid negative access: off=-80 | 1 | bpf_wq_work |
| loading | R1 is ptr_x86_hybrid_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | intel_pmu_filter |
| loading | R1 is ptr_xa_node invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | node_tag_clear |
| loading | R1 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xfffffffffffffff8) | 1 | __radix_tree_delete |
| loading | R1 pointer ^= pointer prohibited | 1 | unix_create1 |
| loading | R1 pointer arithmetic on trusted_btf_func_or_null prohibited | 1 | do_one_initcall |
| loading | R1 pointer \|= pointer prohibited | 1 | vma_merge_new_range |
| loading | R12 invalid mem access 'ptr_or_null_' | 1 | smp_text_poke_batch_finish |
| loading | R12 invalid mem access 'untrusted_btf_func_or_null' | 1 | find_entry |
| loading | R12 is ptr_cgroup_subsys_state invalid negative access: off=-32 | 1 | cgroup_path_ns_locked |
| loading | R12 is ptr_dx_entry invalid negative access: off=-8 | 1 | dx_insert_block |
| loading | R12 is ptr_gro_node invalid variable offset: off=0, var_off=(0x0; 0xf8) | 1 | dev_gro_receive |
| loading | R12 is ptr_hrtimer invalid negative access: off=-288 | 1 | napi_watchdog |
| loading | R12 is ptr_inode invalid negative access: off=-148 | 1 | __ext4_iget |
| loading | R12 is ptr_inode invalid negative access: off=-56 | 1 | ext4_fc_init_inode |
| loading | R12 is ptr_inode invalid negative access: off=-72 | 1 | proc_loginuid_write |
| loading | R12 is ptr_key_vector invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | fib_trie_get_next |
| loading | R12 is ptr_list_head invalid negative access: off=-160 | 1 | netdev_get_by_flags_rcu |
| loading | R12 is ptr_list_head invalid negative access: off=-8 | 1 | __is_module_percpu_address |
| loading | R12 is ptr_lruvec invalid negative access: off=-64 | 1 | check_move_unevictable_folios |
| loading | R12 is ptr_memblock_region invalid negative access: off=-24 | 1 | __next_mem_range |
| loading | R12 is ptr_module invalid variable offset: off=320, var_off=(0x0; 0x7f8) | 1 | move_module |
| loading | R12 is ptr_rb_node invalid negative access: off=-16 | 1 | ns_tree_lookup_rcu |
| loading | R12 is ptr_rb_node invalid negative access: off=-568 | 1 | bpf_ksym_find |
| loading | R12 is ptr_task_struct invalid variable offset: off=808, var_off=(0x0; 0x1ffffff8) | 1 | cpudl_find |
| loading | R12 pointer arithmetic with <<= operator prohibited | 1 | out_of_line_wait_on_bit_timeout |
| loading | R2 bitwise operator &= on pointer prohibited | 1 | copy_user_flushcache |
| loading | R2 invalid mem access 'untrusted_btf_func' | 1 | tcp_rcv_synrecv_state_fastopen |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | find_later_rq |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | msi_set_affinity |
| loading | R2 is ptr_acpi_table_desc invalid variable offset: off=20, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_parse_root_table |
| loading | R2 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_call_control_method |
| loading | R2 is ptr_address_space invalid negative access: off=-1 | 1 | folio_lock_anon_vma_read |
| loading | R2 is ptr_backtrack_state invalid variable offset: off=12, var_off=(0x0; 0x3fc) | 1 | bpf_bt_sync_linked_regs |
| loading | R2 is ptr_bio invalid negative access: off=-24 | 1 | iomap_init_ioend |
| loading | R2 is ptr_bio invalid negative access: off=-48 | 1 | __blkdev_direct_IO |
| loading | R2 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_rq_ctx_init |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | bpf_free_kfunc_btf_tab |
| loading | R2 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | bpf_selem_unlink_storage_nolock_misc |
| loading | R2 is ptr_bpf_map invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_push_elem |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | bpf_prepare_filter |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=96, var_off=(0x0; 0x7fffffff8) | 1 | bpf_patch_insn_single |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | mark_btf_ld_reg |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=88, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_unknown |
| loading | R2 is ptr_bpf_stack_map invalid variable offset: off=360, var_off=(0x0; 0x7fffffff8) | 1 | stack_map_delete_elem |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=3310, var_off=(0x0; 0x7fffffffff0) | 1 | check_fastcall_stack_contract |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=64, var_off=(0x0; 0x3fffffffff0) | 1 | check_max_stack_depth |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=80, var_off=(0x0; 0x7fffffff8) | 1 | __add_used_map |
| loading | R2 is ptr_btf_struct_ops_tab invalid negative access: off=-8 | 1 | bpf_struct_ops_map_alloc |
| loading | R2 is ptr_btf_type invalid negative access: off=-4 | 1 | bpf_native_abi_plan |
| loading | R2 is ptr_btf_type invalid variable offset: off=8, var_off=(0x0; 0x7fff8) | 1 | btf_distill_native_func_proto |
| loading | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | __set_cpus_allowed_ptr_locked |
| loading | R2 is ptr_device invalid negative access: off=-152 | 1 | pci_sort_bf_cmp |
| loading | R2 is ptr_device invalid negative access: off=-492 | 1 | acpi_init_device_object |
| loading | R2 is ptr_device_driver invalid negative access: off=-24 | 1 | platform_shutdown |
| loading | R2 is ptr_device_driver invalid negative access: off=-56 | 1 | pnp_bus_match |
| loading | R2 is ptr_elf64_shdr invalid negative access: off=-8 | 1 | module_enforce_rwx_sections |
| loading | R2 is ptr_flow_dissector_key invalid negative access: off=-8 | 1 | skb_flow_dissector_init |
| loading | R2 is ptr_folio_batch invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | filemap_get_folios_contig |
| loading | R2 is ptr_fsnotify_event invalid variable offset: off=0, var_off=(0x0; 0x3ff) | 1 | fanotify_merge |
| loading | R2 is ptr_fwnode_handle invalid negative access: off=-32 | 1 | waiting_for_supplier_show |
| loading | R2 is ptr_genl_split_ops invalid negative access: off=-3 | 1 | genl_get_cmd |
| loading | R2 is ptr_hlist_node invalid negative access: off=-24 | 1 | ping_get_port |
| loading | R2 is ptr_inode invalid negative access: off=-152 | 1 | find_group_orlov |
| loading | R2 is ptr_inode invalid negative access: off=-220 | 1 | ext4_ext_tree_init |
| loading | R2 is ptr_inode invalid negative access: off=-48 | 1 | proc_get_link |
| loading | R2 is ptr_inode invalid negative access: off=-624 | 1 | blkdev_mmap_prepare |
| loading | R2 is ptr_inode invalid negative access: off=-8 | 1 | proc_ns_get_link |
| loading | R2 is ptr_inode invalid negative access: off=-96 | 1 | unix_get_socket |
| loading | R2 is ptr_insn invalid variable offset: off=0, var_off=(0x0; 0x1ff) | 1 | insn_get_opcode |
| loading | R2 is ptr_irq_work invalid negative access: off=-16 | 1 | worker_for_call_rcu |
| loading | R2 is ptr_kern_ipc_perm invalid variable offset: off=288, var_off=(0x0; 0x3fffc0) | 1 | __do_semtimedop |
| loading | R2 is ptr_list_head invalid negative access: off=-160 | 1 | cgroup_migrate_execute |
| loading | R2 is ptr_list_head invalid negative access: off=-200 | 1 | nr_blockdev_pages |
| loading | R2 is ptr_list_head invalid negative access: off=-30 | 1 | dev_add_offload |
| loading | R2 is ptr_list_head invalid negative access: off=-36 | 1 | kmem_cache_iter_seq_start |
| loading | R2 is ptr_list_head invalid negative access: off=-4 | 1 | netif_napi_add_weight_locked |
| loading | R2 is ptr_list_head invalid negative access: off=-56 | 1 | locks_move_blocks |
| loading | R2 is ptr_list_head invalid negative access: off=-64 | 1 | __clocksource_watchdog_kthread |
| loading | R2 is ptr_list_head invalid negative access: off=-88 | 1 | handle_ioapic_add |
| loading | R2 is ptr_llist_node invalid negative access: off=-136 | 1 | blk_complete_reqs |
| loading | R2 is ptr_llist_node invalid negative access: off=-272 | 1 | free_ipc |
| loading | R2 is ptr_maple_node invalid variable offset: off=8, var_off=(0x0; 0xff8) | 1 | cp_dst_to_slots |
| loading | R2 is ptr_mq_inflight invalid variable offset: off=8, var_off=(0x0; 0x4) | 1 | blk_mq_check_in_driver |
| loading | R2 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_pick_tx |
| loading | R2 is ptr_ns_common invalid negative access: off=-64 | 1 | pidns_install |
| loading | R2 is ptr_ns_common invalid negative access: off=-72 | 1 | pidns_get_parent |
| loading | R2 is ptr_pci_dev invalid variable offset: off=1440, var_off=(0x0; 0x3fffffffc) | 1 | pci_restore_config_space_range |
| loading | R2 is ptr_pci_saved_state invalid variable offset: off=4, var_off=(0x0; 0x1ffffffff) | 1 | pci_load_saved_state |
| loading | R2 is ptr_pglist_data invalid variable offset: off=0, var_off=(0x0; 0x3ffffffffc0) | 1 | wakeup_kswapd |
| loading | R2 is ptr_pid invalid variable offset: off=8, var_off=(0x0; 0x1ffffffff0) | 1 | free_pid |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0x3ff8) | 1 | x86_setup_perfctr |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | lnl_latency_data |
| loading | R2 is ptr_pool_workqueue invalid variable offset: off=28, var_off=(0x0; 0x3c) | 1 | pwq_dec_nr_in_flight |
| loading | R2 is ptr_rb_node invalid negative access: off=-8 | 1 | find_vmap_area_exceed_addr_lock |
| loading | R2 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_next_pushable_dl_task |
| loading | R2 is ptr_sockaddr_unsized invalid variable offset: off=2, var_off=(0x0; 0x7f) | 1 | unix_bind |
| loading | R2 is ptr_tcp_sock invalid variable offset: off=1736, var_off=(0x0; 0xc) | 1 | tcp_accecn_process |
| loading | R2 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0xffffffff) | 1 | __hvc_poll |
| loading | R2 is ptr_work_struct invalid negative access: off=-8 | 1 | delayed_vfree_work |
| loading | R2 pointer &= pointer prohibited | 1 | sock_hash_update_common |
| loading | R2 pointer arithmetic on btf_func_or_null prohibited | 1 | close_pipe_on_cpu |
| loading | R2 pointer arithmetic with <<= operator prohibited | 1 | ext4_mb_seq_structs_summary_show |
| loading | R3 bitwise operator \|= on pointer prohibited | 1 | ww_mutex_trylock |
| loading | R3 invalid mem access 'rdonly_mem_or_null' | 1 | text_poke_early |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23e00; 0x1fe) | 1 | get_random_u16 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23e00; 0xff) | 1 | get_random_u8 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23f00; 0xfc) | 1 | get_random_u32 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23f80; 0x78) | 1 | get_random_u64 |
| loading | R3 is ptr_aa_label invalid variable offset: off=80, var_off=(0x0; 0x3fffffff8) | 1 | seq_ns_nsstacked_show |
| loading | R3 is ptr_bpf_bloom_filter invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_peek_elem |
| loading | R3 is ptr_bpf_insn_aux_data invalid negative access: off=-6 | 1 | bpf_prune_dead_branches |
| loading | R3 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=16, var_off=(0x0; 0xffffffff8) | 1 | find_kfunc_desc_btf |
| loading | R3 is ptr_bpf_mprog_entry invalid variable offset: off=0, var_off=(0x0; 0x1f8) | 1 | bpf_mprog_attach |
| loading | R3 is ptr_bpf_prog invalid negative access: off=-3 | 1 | ebpfos_prog_native_result2 |
| loading | R3 is ptr_bpf_verifier_env invalid variable offset: off=8, var_off=(0x0; 0x7fffffffff0) | 1 | add_subprog_and_kfunc |
| loading | R3 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | btf_resolve |
| loading | R3 is ptr_cpumap invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | matrix_alloc_area |
| loading | R3 is ptr_cpupri invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpupri_set |
| loading | R3 is ptr_device invalid negative access: off=-376 | 1 | acpi_device_set_power |
| loading | R3 is ptr_device_driver invalid negative access: off=-8 | 1 | acpi_notify_device |
| loading | R3 is ptr_ebpfos_ptview_change invalid negative access: off=-16 | 1 | ebpfos_ptview_prepare |
| loading | R3 is ptr_ethtool_forced_speed_map invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | ethtool_forced_speed_maps_init |
| loading | R3 is ptr_ext4_group_info invalid variable offset: off=88, var_off=(0x0; 0x4) | 1 | ext4_mb_mark_free_simple |
| loading | R3 is ptr_fwnode_handle invalid negative access: off=-32 | 1 | device_links_check_suppliers |
| loading | R3 is ptr_fwnode_handle invalid negative access: off=-8 | 1 | pci_acpi_program_hp_params |
| loading | R3 is ptr_hrtimer_cpu_base invalid variable offset: off=0, var_off=(0x20; 0xc0) | 1 | __hrtimer_run_queues |
| loading | R3 is ptr_inode invalid negative access: off=-144 | 1 | ext4_iomap_begin |
| loading | R3 is ptr_inode invalid negative access: off=-218 | 1 | ext4_ext_check_inode |
| loading | R3 is ptr_inode invalid negative access: off=-24 | 1 | ovl_set_redirect |
| loading | R3 is ptr_inode invalid negative access: off=-624 | 1 | setup_bdev_super |
| loading | R3 is ptr_inode invalid negative access: off=-8 | 1 | ovl_set_impure |
| loading | R3 is ptr_insn invalid variable offset: off=8, var_off=(0x0; 0xff) | 1 | insn_is_nop |
| loading | R3 is ptr_kern_ipc_perm invalid variable offset: off=288, var_off=(0x0; 0x3fffc0) | 1 | freeary |
| loading | R3 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_unmap |
| loading | R3 is ptr_list_head invalid negative access: off=-144 | 1 | trace_kprobe_on_func_entry |
| loading | R3 is ptr_list_head invalid negative access: off=-232 | 1 | srcu_init |
| loading | R3 is ptr_list_head invalid negative access: off=-8 | 1 | lookup_module_symbol_name |
| loading | R3 is ptr_list_head invalid negative access: off=-88 | 1 | __kmem_cache_create_args |
| loading | R3 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | pcpu_balance_workfn |
| loading | R3 is ptr_maple_copy invalid variable offset: off=0, var_off=(0x0; 0x1ff8) | 1 | cp_is_new_root |
| loading | R3 is ptr_memblock_region invalid negative access: off=-24 | 1 | __next_mem_range_rev |
| loading | R3 is ptr_mm_struct invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | unuse_temporary_mm |
| loading | R3 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netif_set_real_num_tx_queues |
| loading | R3 is ptr_netlink_policy_dump_state invalid variable offset: off=16, var_off=(0x0; 0xffffffff0) | 1 | netlink_policy_dump_write |
| loading | R3 is ptr_nlmsghdr invalid variable offset: off=0, var_off=(0x0; 0x1fffc) | 1 | neigh_delete |
| loading | R3 is ptr_pci_dev invalid negative access: off=-8 | 1 | acpi_pci_config_space_access |
| loading | R3 is ptr_pci_dev invalid variable offset: off=24, var_off=(0x10; 0x7c0) | 1 | pci_ea_init |
| loading | R3 is ptr_perf_event invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | intel_pmu_late_setup |
| loading | R3 is ptr_perf_event invalid variable offset: off=376, var_off=(0x0; 0xffffff8) | 1 | intel_pmu_enable_event |
| loading | R3 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 1 | adjust_managed_page_count |
| loading | R3 is ptr_simple_xattr invalid variable offset: off=8, var_off=(0x0; 0xffffffffffffffff) | 1 | simple_xattr_add |
| loading | R3 is ptr_slab_sheaf invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | kmem_cache_alloc_from_sheaf_noprof |
| loading | R3 is ptr_task_struct invalid variable offset: off=808, var_off=(0x0; 0x1ffffff8) | 1 | migration_cpu_stop |
| loading | R3 is ptr_timer_base invalid variable offset: off=0, var_off=(0x0; 0xf8) | 1 | detach_if_pending |
| loading | R3 is ptr_topa invalid negative access: off=-8 | 1 | topa_insert_table |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_poll_remote |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff) | 1 | tty_prepare_flip_string |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0x1ffffffff) | 1 | uart_insert_char |
| loading | R3 is ptr_watchdog_cpu_data invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | watchdog_check_skew |
| loading | R3 is ptr_writeback_control invalid variable offset: off=48, var_off=(0x0; 0x7f8) | 1 | writeback_iter |
| loading | R3 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_del_exclusive |
| loading | R3 is ptr_zone invalid variable offset: off=256, var_off=(0x0; 0x3ffffffff8) | 1 | try_to_claim_block |
| loading | R3 pointer arithmetic on btf_func_or_null prohibited | 1 | css_populate_dir |
| loading | R4 bitwise operator &= on pointer prohibited | 1 | arch_wb_cache_pmem |
| loading | R4 bitwise operator \|= on pointer prohibited | 1 | mutex_trylock |
| loading | R4 invalid mem access 'percpu_untrusted_ptr_or_null_' | 1 | css_rstat_flush |
| loading | R4 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | bpf_d_path |
| loading | R4 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | __vunmap_range_noflush |
| loading | R4 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x25c00; 0x1f8) | 1 | check_deadlock_ABBA |
| loading | R4 is ptr_bpf_insn_aux_data invalid variable offset: off=-153, var_off=(0x0; 0x1fffffffff8) | 1 | bpf_patch_insn_data |
| loading | R4 is ptr_btf_record invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff0) | 1 | btf_record_find |
| loading | R4 is ptr_ext4_group_info invalid variable offset: off=88, var_off=(0x0; 0x7fc) | 1 | mb_set_largest_free_order |
| loading | R4 is ptr_inode invalid negative access: off=-108 | 1 | memfd_add_seals |
| loading | R4 is ptr_inode invalid negative access: off=-144 | 1 | ext4_rename2 |
| loading | R4 is ptr_inode invalid negative access: off=-224 | 1 | swap_inode_data |
| loading | R4 is ptr_inode invalid negative access: off=-48 | 1 | proc_reg_llseek |
| loading | R4 is ptr_inode invalid negative access: off=-72 | 1 | get_proc_task_net |
| loading | R4 is ptr_inode invalid negative access: off=-88 | 1 | __track_dentry_update |
| loading | R4 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_map |
| loading | R4 is ptr_lruvec invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | isolate_lru_folios |
| loading | R4 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | ptrace_event_pid |
| loading | R4 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 1 | get_pid_task |
| loading | R4 is ptr_rb_node invalid negative access: off=-104 | 1 | elv_rb_add |
| loading | R4 is ptr_rule_generation invalid variable offset: off=552, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_bind_view |
| loading | R4 is ptr_sk_buff invalid variable offset: off=0, var_off=(0x4c; 0x2) | 1 | ipv6_gro_receive |
| loading | R4 is ptr_sock invalid variable offset: off=1500, var_off=(0x0; 0x3fc) | 1 | tcp_chrono_stop |
| loading | R4 is ptr_trace_iterator invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | print_trace_fmt |
| loading | R4 is ptr_work_struct invalid negative access: off=-344 | 1 | blk_mq_timeout_work |
| loading | R4 max value is outside of the allowed memory range | 1 | acpi_rs_get_resource_source |
| loading | R4 pointer += pointer prohibited | 1 | __lookup_mnt |
| loading | R4 pointer ^= pointer prohibited | 1 | arp_hash |
| loading | R4 pointer arithmetic with <<= operator prohibited | 1 | wake_up_bit |
| loading | R5 !read_ok | 1 | __ext4_sb_bread_gfp |
| loading | R5 32-bit pointer arithmetic prohibited | 1 | __d_lookup_unhash |
| loading | R5 bitwise operator \|= on pointer prohibited | 1 | insert_work |
| loading | R5 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | napi_skb_cache_get_bulk |
| loading | R5 is ptr_bpf_idmap invalid negative access: off=-4 | 1 | check_ids |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_get_kfunc_addr |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=340, var_off=(0x0; 0x7ffffffff8) | 1 | bpf_jit_find_kfunc_model |
| loading | R5 is ptr_bpf_verifier_log invalid variable offset: off=36, var_off=(0x0; 0x3ff) | 1 | bpf_verifier_vlog |
| loading | R5 is ptr_btf_type invalid variable offset: off=0, var_off=(0x0; 0xffffc) | 1 | btf_datasec_resolve |
| loading | R5 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | env_stack_push |
| loading | R5 is ptr_bts_buffer invalid variable offset: off=80, var_off=(0x0; 0x1fffffffe0) | 1 | bts_buffer_reset |
| loading | R5 is ptr_cea_exception_stacks invalid negative access: off=-16 | 1 | get_stack_info_noinstr |
| loading | R5 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ff8) | 1 | x86_match_cpu |
| loading | R5 is ptr_ebpfos_rule_decision invalid negative access: off=-8 | 1 | ebpfos_rule_cache_quiescent_inherit |
| loading | R5 is ptr_ext4_ext_path invalid negative access: off=-8 | 1 | ext4_ext_next_allocated_block |
| loading | R5 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 1 | filemap_get_read_batch |
| loading | R5 is ptr_hlist_node invalid negative access: off=-912 | 1 | __udp4_lib_lookup |
| loading | R5 is ptr_hlist_nulls_node invalid negative access: off=-64 | 1 | inet_ehash_insert |
| loading | R5 is ptr_inode invalid negative access: off=-648 | 1 | blkdev_uring_cmd |
| loading | R5 is ptr_inode invalid negative access: off=-656 | 1 | blkdev_ioctl |
| loading | R5 is ptr_inode invalid negative access: off=-664 | 1 | blkdev_read_iter |
| loading | R5 is ptr_inode invalid negative access: off=-88 | 1 | shmem_swap_usage |
| loading | R5 is ptr_kern_ipc_perm invalid variable offset: off=12, var_off=(0x0; 0xffffffffffffffff) | 1 | ipc_addid |
| loading | R5 is ptr_list_head invalid negative access: off=-1228 | 1 | seccomp_attach_filter |
| loading | R5 is ptr_list_head invalid negative access: off=-16 | 1 | plist_del |
| loading | R5 is ptr_list_head invalid negative access: off=-24 | 1 | tcp_ca_find |
| loading | R5 is ptr_list_head invalid negative access: off=-32 | 1 | cgroup_migrate_add_src |
| loading | R5 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | ext4_finish_bio |
| loading | R5 is ptr_metadata_dst invalid variable offset: off=0, var_off=(0x0; 0x1f8) | 1 | __metadata_dst_init |
| loading | R5 is ptr_net_device invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | dev_addr_mod |
| loading | R5 is ptr_ns_common invalid negative access: off=-56 | 1 | nsfs_fh_to_dentry |
| loading | R5 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | page_pool_refill_alloc_cache |
| loading | R5 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | bpf_iter_attach_task |
| loading | R5 is ptr_sem_array invalid variable offset: off=288, var_off=(0x0; 0x3fffc0) | 1 | sem_unlock |
| loading | R5 is ptr_sk_msg invalid variable offset: off=24, var_off=(0x0; 0x1ffffff8) | 1 | sk_psock_msg_verdict |
| loading | R5 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_poll_wait |
| loading | R5 is ptr_trace_pid_list invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | trace_pid_list_clear |
| loading | R5 is ptr_ucounts invalid variable offset: off=56, var_off=(0x0; 0x7fffffff8) | 1 | dec_ucount |
| loading | R5 pointer += pointer prohibited | 1 | lookup_mountpoint |
| loading | R5 pointer ^= pointer prohibited | 1 | rb_update_meta_page |
| loading | R6 bitwise operator \|= on pointer prohibited | 1 | rwsem_down_read_slowpath |
| loading | R6 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | __alloc_skb |
| loading | R6 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | ebpfos_ptview_irq_enter |
| loading | R6 is ptr_acpi_table_desc invalid variable offset: off=16, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_parse_fadt |
| loading | R6 is ptr_bio invalid negative access: off=-64 | 1 | blkdev_bio_end_io_async |
| loading | R6 is ptr_bpf_mprog_bundle invalid variable offset: off=7, var_off=(0x0; 0x3f8) | 1 | bpf_mprog_detach |
| loading | R6 is ptr_bpf_verifier_env invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 1 | bpf_compute_subprog_arg_access |
| loading | R6 is ptr_callback_head invalid negative access: off=-104 | 1 | kernfs_free_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-12 | 1 | bpf_ebpfos_map_external_put_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-136 | 1 | __d_free_external |
| loading | R6 is ptr_callback_head invalid negative access: off=-16 | 1 | __bpf_event_entry_free |
| loading | R6 is ptr_callback_head invalid negative access: off=-168 | 1 | delayed_put_task_struct |
| loading | R6 is ptr_callback_head invalid negative access: off=-20 | 1 | __xdp_mem_allocator_rcu_free |
| loading | R6 is ptr_callback_head invalid negative access: off=-256 | 1 | deferred_put_nlk_sk |
| loading | R6 is ptr_callback_head invalid negative access: off=-312 | 1 | in_dev_free_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-48 | 1 | blk_stat_free_callback_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-56 | 1 | rcu_free_wq |
| loading | R6 is ptr_callback_head invalid negative access: off=-72 | 1 | __bpf_prog_put_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-88 | 1 | __free_by_rcu |
| loading | R6 is ptr_device invalid negative access: off=-176 | 1 | part_release |
| loading | R6 is ptr_device invalid negative access: off=-19 | 1 | pci_acpi_cleanup |
| loading | R6 is ptr_device invalid negative access: off=-40 | 1 | acpi_device_probe |
| loading | R6 is ptr_dir_context invalid negative access: off=-16 | 1 | ovl_fill_real |
| loading | R6 is ptr_dx_frame invalid negative access: off=-8 | 1 | ext4_htree_next_block |
| loading | R6 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_set_entry |
| loading | R6 is ptr_fanotify_event invalid variable offset: off=1, var_off=(0x0; 0x3ff) | 1 | fanotify_event_len |
| loading | R6 is ptr_fwnode_handle invalid negative access: off=-16 | 1 | acpi_fwnode_get_name |
| loading | R6 is ptr_hlist_node invalid negative access: off=-24 | 1 | raw_icmp_error |
| loading | R6 is ptr_hlist_node invalid negative access: off=-40 | 1 | printk_kthreads_check_locked |
| loading | R6 is ptr_hlist_node invalid variable offset: off=-56, var_off=(0x0; 0x1ffffff8) | 1 | trace_rb_cpu_prepare |
| loading | R6 is ptr_hrtimer invalid negative access: off=-1712 | 1 | tcp_compressed_ack_kick |
| loading | R6 is ptr_hrtimer invalid negative access: off=-200 | 1 | perf_swevent_hrtimer |
| loading | R6 is ptr_hrtimer invalid negative access: off=-56 | 1 | perf_mux_hrtimer_handler |
| loading | R6 is ptr_inode invalid negative access: off=-108 | 1 | shmem_setattr |
| loading | R6 is ptr_inode invalid negative access: off=-168 | 1 | ext4_ext_swap_inode_data |
| loading | R6 is ptr_inode invalid negative access: off=-24 | 1 | ovl_inode_init |
| loading | R6 is ptr_inode invalid negative access: off=-656 | 1 | inode_io_list_del |
| loading | R6 is ptr_inode invalid negative access: off=-8 | 1 | ovl_nlink_end |
| loading | R6 is ptr_kernel_param invalid negative access: off=-16 | 1 | module_destroy_params |
| loading | R6 is ptr_kobject invalid negative access: off=-152 | 1 | blk_mq_hw_sysfs_release |
| loading | R6 is ptr_kthread_work invalid negative access: off=-264 | 1 | pwq_release_workfn |
| loading | R6 is ptr_list_head invalid negative access: off=-1224 | 1 | prepare_signal |
| loading | R6 is ptr_list_head invalid negative access: off=-160 | 1 | reclaim_and_purge_vmap_areas |
| loading | R6 is ptr_list_head invalid negative access: off=-192 | 1 | unregister_netdevice_many_notify |
| loading | R6 is ptr_list_head invalid negative access: off=-280 | 1 | dev_map_notification |
| loading | R6 is ptr_list_head invalid negative access: off=-32 | 1 | css_set_move_task |
| loading | R6 is ptr_list_head invalid negative access: off=-4 | 1 | task_get_cgroup1 |
| loading | R6 is ptr_list_head invalid negative access: off=-464 | 1 | __perf_event_read_value |
| loading | R6 is ptr_list_head invalid negative access: off=-48 | 1 | pools_show |
| loading | R6 is ptr_list_head invalid negative access: off=-56 | 1 | device_links_flush_sync_list |
| loading | R6 is ptr_list_head invalid negative access: off=-64 | 1 | timerfd_clock_was_set |
| loading | R6 is ptr_list_head invalid negative access: off=-664 | 1 | blk_mq_unquiesce_tagset |
| loading | R6 is ptr_list_head invalid negative access: off=-768 | 1 | blk_mq_update_nr_hw_queues |
| loading | R6 is ptr_list_head invalid negative access: off=-860 | 1 | __set_oom_adj |
| loading | R6 is ptr_list_head invalid negative access: off=-96 | 1 | acpi_ioapic_remove |
| loading | R6 is ptr_loop_cmd invalid negative access: off=-216 | 1 | lo_rw_aio_do_completion |
| loading | R6 is ptr_map_range invalid negative access: off=-16 | 1 | adjust_range_page_size_mask |
| loading | R6 is ptr_module invalid negative access: off=-12 | 1 | module_enable_text_rox |
| loading | R6 is ptr_ns_common invalid negative access: off=-32 | 1 | ipcns_install |
| loading | R6 is ptr_ns_common invalid negative access: off=-56 | 1 | utsns_install |
| loading | R6 is ptr_ns_common invalid negative access: off=-88 | 1 | netns_install |
| loading | R6 is ptr_ovl_fs_context_layer invalid negative access: off=-8 | 1 | ovl_reset_lowerdirs |
| loading | R6 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | __page_pool_alloc_netmems_slow |
| loading | R6 is ptr_scatterlist invalid negative access: off=-32 | 1 | skb_to_sgvec |
| loading | R6 is ptr_sem_array invalid variable offset: off=0, var_off=(0x38; 0x7fffc0) | 1 | do_smart_update |
| loading | R6 is ptr_sem_array invalid variable offset: off=264, var_off=(0x0; 0x3fffc0) | 1 | perform_atomic_semop_slow |
| loading | R6 is ptr_sk_msg invalid variable offset: off=44, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_trim |
| loading | R6 is ptr_task_struct invalid variable offset: off=0, var_off=(0x580; 0x78) | 1 | arm_timer |
| loading | R6 is ptr_task_struct invalid variable offset: off=2432, var_off=(0x0; 0x7fffffff8) | 1 | ptrace_set_debugreg |
| loading | R6 is ptr_timer_list invalid negative access: off=-120 | 1 | tcp_write_timer |
| loading | R6 is ptr_timer_list invalid negative access: off=-264 | 1 | serial8250_backup_timeout |
| loading | R6 is ptr_timer_list invalid negative access: off=-456 | 1 | neigh_proxy_process |
| loading | R6 is ptr_timer_list invalid negative access: off=-47 | 1 | est_timer |
| loading | R6 is ptr_timer_list invalid negative access: off=-56 | 1 | neigh_timer_handler |
| loading | R6 is ptr_timer_list invalid negative access: off=-584 | 1 | wake_oom_reaper |
| loading | R6 is ptr_timer_list invalid negative access: off=-624 | 1 | print_daily_error_info |
| loading | R6 is ptr_timer_list invalid negative access: off=-800 | 1 | tcp_keepalive_timer |
| loading | R6 is ptr_tracepoint_func invalid negative access: off=-8 | 1 | tracepoint_probe_unregister |
| loading | R6 is ptr_vfsmount invalid negative access: off=-16 | 1 | init_mount_tree |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-16 | 1 | wake_page_function |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-8 | 1 | aio_poll_wake |
| loading | R6 is ptr_wake_q_node invalid negative access: off=-1784 | 1 | wake_up_q |
| loading | R6 is ptr_work_struct invalid negative access: off=-112 | 1 | virtnet_config_changed_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-1304 | 1 | update_super_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-280 | 1 | __cpu_map_entry_free |
| loading | R6 is ptr_work_struct invalid negative access: off=-32 | 1 | do_ploaddata_rmfs |
| loading | R6 is ptr_work_struct invalid negative access: off=-328 | 1 | destroy_pid_namespace_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-336 | 1 | free_user_ns |
| loading | R6 is ptr_work_struct invalid negative access: off=-368 | 1 | sk_psock_destroy |
| loading | R6 is ptr_work_struct invalid negative access: off=-392 | 1 | wb_workfn |
| loading | R6 is ptr_work_struct invalid negative access: off=-48 | 1 | entry_release_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-856 | 1 | bpf_prog_free_deferred |
| loading | R6 is ptr_work_struct invalid negative access: off=-956 | 1 | module_section_image_free_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-96 | 1 | css_release_work_fn |
| loading | R6 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_add_exclusive |
| loading | R6 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xfffffffffffffff8) | 1 | __radix_tree_replace |
| loading | R6 pointer += pointer prohibited | 1 | pfn_range_intersects_zones |
| loading | R6 pointer arithmetic with <<= operator prohibited | 1 | folio_copy |
| loading | R6 pointer arithmetic with >>= operator prohibited | 1 | shmem_add_to_page_cache |
| loading | R7 invalid mem access 'rdonly_mem_or_null' | 1 | strlcat |
| loading | R7 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | populate_extra_pmd |
| loading | R7 is ptr___kernel_sockaddr_storage invalid negative access: off=-4 | 1 | set_mcast_msfilter |
| loading | R7 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | intel_pmu_disable_event_ext |
| loading | R7 is ptr_bio invalid negative access: off=-36 | 1 | ioend_writeback_end_bio |
| loading | R7 is ptr_blk_mq_ops invalid negative access: off=-424 | 1 | blk_mq_alloc_sched_ctx_batch |
| loading | R7 is ptr_bpf_insn invalid negative access: off=-2 | 1 | add_kfunc_in_insns |
| loading | R7 is ptr_bpf_insn invalid negative access: off=-8 | 1 | bpf_jit_get_call_exception |
| loading | R7 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_fixup_kfunc_call |
| loading | R7 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | __check_reg_arg |
| loading | R7 is ptr_bpf_stack_state invalid negative access: off=-108 | 1 | destroy_if_dynptr_stack_slot |
| loading | R7 is ptr_bpf_verifier_env invalid variable offset: off=4312, var_off=(0x0; 0x7fffffffff0) | 1 | grow_stack_state |
| loading | R7 is ptr_callback_head invalid negative access: off=-128 | 1 | put_cred_rcu |
| loading | R7 is ptr_callback_head invalid negative access: off=-312 | 1 | perf_pending_task |
| loading | R7 is ptr_callback_head invalid negative access: off=-32 | 1 | percpu_ref_switch_to_atomic_rcu |
| loading | R7 is ptr_callback_head invalid negative access: off=-648 | 1 | __sk_destruct |
| loading | R7 is ptr_cgroup_subsys_state invalid variable offset: off=40, var_off=(0x0; 0xffffffff) | 1 | cgroup_addrm_files |
| loading | R7 is ptr_device invalid negative access: off=-100 | 1 | pci_uevent |
| loading | R7 is ptr_device invalid negative access: off=-11 | 1 | virtio_dev_remove |
| loading | R7 is ptr_device invalid negative access: off=-152 | 1 | pci_acpi_setup |
| loading | R7 is ptr_device invalid negative access: off=-176 | 1 | printk_all_partitions |
| loading | R7 is ptr_device_driver invalid negative access: off=-40 | 1 | platform_probe |
| loading | R7 is ptr_device_driver invalid negative access: off=-8 | 1 | acpi_device_remove |
| loading | R7 is ptr_fetch_insn invalid negative access: off=-16 | 1 | process_fetch_insn |
| loading | R7 is ptr_fsnotify_mark invalid negative access: off=-8 | 1 | audit_mark_handle_event |
| loading | R7 is ptr_hlist_node invalid negative access: off=-152 | 1 | scan_positives |
| loading | R7 is ptr_hlist_nulls_node invalid negative access: off=-54 | 1 | inet_twsk_purge |
| loading | R7 is ptr_hrtimer invalid negative access: off=-4 | 1 | dl_task_timer |
| loading | R7 is ptr_hrtimer invalid negative access: off=-84 | 1 | inactive_task_timer |
| loading | R7 is ptr_inode invalid negative access: off=-172 | 1 | ext4_resize_fs |
| loading | R7 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_set_redirect |
| loading | R7 is ptr_inode invalid negative access: off=-52 | 1 | ext4_fc_write_inode_data |
| loading | R7 is ptr_inode invalid negative access: off=-640 | 1 | bdev_free_inode |
| loading | R7 is ptr_inode invalid negative access: off=-656 | 1 | writeback_single_inode |
| loading | R7 is ptr_inode invalid negative access: off=-8 | 1 | ovl_verify_lowerdata |
| loading | R7 is ptr_inode invalid negative access: off=-88 | 1 | shmem_getattr |
| loading | R7 is ptr_inode invalid negative access: off=-96 | 1 | shmem_recalc_inode |
| loading | R7 is ptr_irq_work invalid negative access: off=-192 | 1 | perf_pending_disable |
| loading | R7 is ptr_irq_work invalid negative access: off=-24 | 1 | perf_pending_irq |
| loading | R7 is ptr_irq_work invalid negative access: off=-320 | 1 | rcu_iw_handler |
| loading | R7 is ptr_kernel_param invalid negative access: off=-16 | 1 | do_init_module |
| loading | R7 is ptr_kernfs_node invalid negative access: off=-24 | 1 | kernfs_notify_workfn |
| loading | R7 is ptr_kobject invalid negative access: off=-320 | 1 | queue_attr_show |
| loading | R7 is ptr_kobject invalid negative access: off=-40 | 1 | pci_slot_release |
| loading | R7 is ptr_list_head invalid negative access: off=-1016 | 1 | __linkwatch_run_queue |
| loading | R7 is ptr_list_head invalid negative access: off=-104 | 1 | rt_flush_dev |
| loading | R7 is ptr_list_head invalid negative access: off=-112 | 1 | task_seq_get_next |
| loading | R7 is ptr_list_head invalid negative access: off=-128 | 1 | perm_group_watchdog |
| loading | R7 is ptr_list_head invalid negative access: off=-136 | 1 | propagate_umount |
| loading | R7 is ptr_list_head invalid negative access: off=-168 | 1 | __disable_trace_kprobe |
| loading | R7 is ptr_list_head invalid negative access: off=-184 | 1 | cgroup_migrate_prepare_dst |
| loading | R7 is ptr_list_head invalid negative access: off=-200 | 1 | sync_bdevs |
| loading | R7 is ptr_list_head invalid negative access: off=-24 | 1 | audit_update_watch |
| loading | R7 is ptr_list_head invalid negative access: off=-240 | 1 | loop_process_work |
| loading | R7 is ptr_list_head invalid negative access: off=-304 | 1 | perf_event_modify_attr |
| loading | R7 is ptr_list_head invalid negative access: off=-32 | 1 | gre_gro_receive |
| loading | R7 is ptr_list_head invalid negative access: off=-352 | 1 | dev_deactivate_many |
| loading | R7 is ptr_list_head invalid negative access: off=-4 | 1 | netdev_nl_napi_dump_one |
| loading | R7 is ptr_list_head invalid negative access: off=-40 | 1 | unregister_trigger |
| loading | R7 is ptr_list_head invalid negative access: off=-48 | 1 | kthreadd |
| loading | R7 is ptr_list_head invalid negative access: off=-64 | 1 | clockevents_suspend |
| loading | R7 is ptr_list_head invalid negative access: off=-76 | 1 | hvc_get_by_index |
| loading | R7 is ptr_llist_node invalid negative access: off=-40 | 1 | cleanup_net |
| loading | R7 is ptr_loop_cmd invalid negative access: off=-184 | 1 | lo_rw_aio |
| loading | R7 is ptr_napi_struct invalid negative access: off=-704 | 1 | virtnet_poll_tx |
| loading | R7 is ptr_net invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __unix_insert_socket |
| loading | R7 is ptr_net_device invalid variable offset: off=128, var_off=(0x0; 0x7fffffff8) | 1 | reset_xps_maps |
| loading | R7 is ptr_netdev_queue invalid negative access: off=-80 | 1 | netdev_unbind_all_sb_channels |
| loading | R7 is ptr_ns_common invalid negative access: off=-88 | 1 | sysfs_init_fs_context |
| loading | R7 is ptr_pnp_driver invalid negative access: off=-24 | 1 | card_remove_first |
| loading | R7 is ptr_rt_rq invalid negative access: off=-384 | 1 | enqueue_top_rt_rq |
| loading | R7 is ptr_sigqueue invalid negative access: off=-88 | 1 | posixtimer_sig_ignore |
| loading | R7 is ptr_sk_msg invalid variable offset: off=44, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_zerocopy_from_iter |
| loading | R7 is ptr_task_struct invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | __resched_curr |
| loading | R7 is ptr_timer_list invalid negative access: off=-56 | 1 | reqsk_timer_handler |
| loading | R7 is ptr_timer_list invalid negative access: off=-760 | 1 | tcp_delack_timer |
| loading | R7 is ptr_trace_event_fields invalid negative access: off=-8 | 1 | event_define_fields |
| loading | R7 is ptr_ubuf_info invalid negative access: off=-16 | 1 | msg_zerocopy_complete |
| loading | R7 is ptr_vfsmount invalid negative access: off=-16 | 1 | path_mount |
| loading | R7 is ptr_work_struct invalid negative access: off=-120 | 1 | destroy_super_work |
| loading | R7 is ptr_work_struct invalid negative access: off=-136 | 1 | entry_retire_work |
| loading | R7 is ptr_work_struct invalid negative access: off=-152 | 1 | srcu_invoke_callbacks |
| loading | R7 is ptr_work_struct invalid negative access: off=-16 | 1 | bio_alloc_rescue |
| loading | R7 is ptr_work_struct invalid negative access: off=-164 | 1 | neigh_managed_work |
| loading | R7 is ptr_work_struct invalid negative access: off=-256 | 1 | cgroup_finish_destroy_work_fn |
| loading | R7 is ptr_work_struct invalid negative access: off=-48 | 1 | aio_poll_complete_work |
| loading | R7 is ptr_work_struct invalid negative access: off=-488 | 1 | release_one_tty |
| loading | R8 32-bit pointer arithmetic prohibited | 1 | skb_checksum_trimmed |
| loading | R8 invalid mem access 'untrusted_btf_func' | 1 | tcp_simple_retransmit |
| loading | R8 is ptr_ invalid negative access: off=-8 | 1 | ext4_find_shared |
| loading | R8 is ptr_Qdisc invalid variable offset: off=512, var_off=(0x0; 0xffc0) | 1 | pfifo_fast_enqueue |
| loading | R8 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | __napi_build_skb |
| loading | R8 is ptr_acpi_table_mrrm invalid variable offset: off=8, var_off=(0x0; 0x1ffff) | 1 | acpi_parse_mrrm |
| loading | R8 is ptr_acpi_walk_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | acpi_ds_obj_stack_pop_and_delete |
| loading | R8 is ptr_audit_aux_data invalid negative access: off=-64 | 1 | audit_log_exit |
| loading | R8 is ptr_bio_vec invalid negative access: off=-8 | 1 | bio_iov_iter_align_down |
| loading | R8 is ptr_btf_decl_tag_index invalid variable offset: off=8, var_off=(0x0; 0x7fffffff0) | 1 | btf_find_next_decl_tag |
| loading | R8 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 1 | btf_struct_resolve |
| loading | R8 is ptr_callback_head invalid negative access: off=-32 | 1 | rcu_sync_func |
| loading | R8 is ptr_ctl_table_set invalid negative access: off=-376 | 1 | net_ctl_set_ownership |
| loading | R8 is ptr_device invalid negative access: off=-96 | 1 | acpi_processor_add |
| loading | R8 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_inode_dec_ref_all |
| loading | R8 is ptr_func_instance invalid variable offset: off=40, var_off=(0x0; 0x7fffffff8) | 1 | alloc_frame_masks |
| loading | R8 is ptr_hlist_node invalid negative access: off=-312 | 1 | resend_irqs |
| loading | R8 is ptr_hrtimer invalid negative access: off=-176 | 1 | posix_timer_fn |
| loading | R8 is ptr_inode invalid negative access: off=-218 | 1 | finish_range |
| loading | R8 is ptr_inode invalid negative access: off=-56 | 1 | proc_pident_instantiate |
| loading | R8 is ptr_inode invalid negative access: off=-616 | 1 | bdev_alloc |
| loading | R8 is ptr_inode invalid negative access: off=-664 | 1 | blkdev_write_iter |
| loading | R8 is ptr_inode invalid negative access: off=-8 | 1 | proc_ns_instantiate |
| loading | R8 is ptr_irq_domain invalid variable offset: off=176, var_off=(0x0; 0x7fffffff8) | 1 | irq_domain_associate_locked |
| loading | R8 is ptr_irq_work invalid negative access: off=-8 | 1 | pid_list_refill_irq |
| loading | R8 is ptr_list_head invalid negative access: off=-1136 | 1 | exit_ptrace |
| loading | R8 is ptr_list_head invalid negative access: off=-136 | 1 | drain_workqueue |
| loading | R8 is ptr_list_head invalid negative access: off=-160 | 1 | vm_map_ram |
| loading | R8 is ptr_list_head invalid negative access: off=-204 | 1 | exit_shm |
| loading | R8 is ptr_list_head invalid negative access: off=-216 | 1 | sync_inodes_sb |
| loading | R8 is ptr_list_head invalid negative access: off=-40 | 1 | netdev_nl_sock_priv_destroy |
| loading | R8 is ptr_list_head invalid negative access: off=-496 | 1 | perf_pmu_unregister |
| loading | R8 is ptr_list_head invalid negative access: off=-528 | 1 | bpf_get_kallsym |
| loading | R8 is ptr_list_head invalid negative access: off=-560 | 1 | __wakeup_flusher_threads_bdi |
| loading | R8 is ptr_list_head invalid negative access: off=-664 | 1 | blk_mq_quiesce_tagset |
| loading | R8 is ptr_list_head invalid negative access: off=-88 | 1 | __has_locked_children |
| loading | R8 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | __iomap_read_end_io |
| loading | R8 is ptr_mem_cgroup_per_node invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | lruvec_lru_size |
| loading | R8 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_set_tc_queue |
| loading | R8 is ptr_netdev_queue invalid negative access: off=-80 | 1 | netdev_unbind_sb_channel |
| loading | R8 is ptr_pci_osc_bit_struct invalid negative access: off=-8 | 1 | decode_osc_bits |
| loading | R8 is ptr_poll_table_entry invalid negative access: off=-8 | 1 | poll_freewait |
| loading | R8 is ptr_rb_node invalid negative access: off=-16 | 1 | insert_vmap_area |
| loading | R8 is ptr_rb_node invalid negative access: off=-8 | 1 | bdi_get_by_id |
| loading | R8 is ptr_rtnl_msg_handler invalid negative access: off=-8 | 1 | __rtnl_register_many |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-392 | 1 | dl_rq_change_utilization |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-412 | 1 | task_non_contending |
| loading | R8 is ptr_timer_list invalid negative access: off=-16 | 1 | kthread_delayed_work_timer_fn |
| loading | R8 is ptr_work_struct invalid negative access: off=-120 | 1 | sk_psock_backlog |
| loading | R8 is ptr_work_struct invalid negative access: off=-52 | 1 | css_killed_work_fn |
| loading | R8 is ptr_work_struct invalid negative access: off=-8 | 1 | process_srcu |
| loading | R8 max value is outside of the allowed memory range | 1 | ident_p4d_init |
| loading | R8 pointer += pointer prohibited | 1 | super_lock |
| loading | R8 pointer arithmetic with >>= operator prohibited | 1 | get_mountpoint |
| loading | R9 invalid mem access 'untrusted_btf_func' | 1 | tcp_write_queue_purge |
| loading | R9 is ptr_audit_tree_refs invalid negative access: off=-8 | 1 | unroll_tree_refs |
| loading | R9 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | try_match_pkt_pointers |
| loading | R9 is ptr_device invalid negative access: off=-152 | 1 | __resource_resize_store |
| loading | R9 is ptr_device invalid negative access: off=-24 | 1 | __pci_write_msi_msg |
| loading | R9 is ptr_device invalid negative access: off=-4 | 1 | pci_msi_update_mask |
| loading | R9 is ptr_dx_frame invalid negative access: off=-24 | 1 | dx_probe |
| loading | R9 is ptr_ext4_super_block invalid variable offset: off=0, var_off=(0x200; 0x7f) | 1 | ext4_sb_setparams |
| loading | R9 is ptr_gro_node invalid variable offset: off=16, var_off=(0x0; 0x18) | 1 | __gro_flush |
| loading | R9 is ptr_hlist_node invalid negative access: off=-8 | 1 | eventpoll_release_file |
| loading | R9 is ptr_hlist_node invalid negative access: off=-98 | 1 | blk_mq_hctx_notify_offline |
| loading | R9 is ptr_hlist_nulls_node invalid negative access: off=-64 | 1 | __inet_lookup_established |
| loading | R9 is ptr_inode invalid negative access: off=-176 | 1 | ext4_ind_remove_space |
| loading | R9 is ptr_inode invalid negative access: off=-218 | 1 | ext4_ext_remove_space |
| loading | R9 is ptr_inode invalid negative access: off=-656 | 1 | trace_event_raw_event_writeback_single_inode_template |
| loading | R9 is ptr_kobject invalid negative access: off=-200 | 1 | blk_mq_hw_sysfs_show |
| loading | R9 is ptr_list_head invalid negative access: off=-336 | 1 | tracing_mark_raw_write |
| loading | R9 is ptr_list_head invalid negative access: off=-368 | 1 | __dev_close_many |
| loading | R9 is ptr_list_head invalid negative access: off=-4 | 1 | proc_cgroup_show |
| loading | R9 is ptr_list_head invalid negative access: off=-496 | 1 | perf_iterate_sb |
| loading | R9 is ptr_list_head invalid negative access: off=-96 | 1 | pci_ioapic_remove |
| loading | R9 is ptr_llist_node invalid negative access: off=-4 | 1 | sched_ttwu_pending |
| loading | R9 is ptr_net_generic invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | ops_init |
| loading | R9 is ptr_poll_table_struct invalid variable offset: off=0, var_off=(0x30; 0x3c0) | 1 | __pollwait |
| loading | R9 is ptr_sigqueue invalid negative access: off=-36 | 1 | posixtimer_deliver_signal |
| loading | R9 is ptr_sk_msg invalid variable offset: off=-32, var_off=(0x0; 0x1fffffffe0) | 1 | sk_psock_skb_ingress_enqueue |
| loading | R9 is ptr_timer_list invalid negative access: off=-144 | 1 | call_rcu_tasks_generic_timer |
| loading | R9 is ptr_trace_pid_list invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | trace_pid_list_set |
| loading | R9 is ptr_tracepoint_func invalid negative access: off=-8 | 1 | tracepoint_add_func |
| loading | R9 is ptr_vfsmount invalid negative access: off=-16 | 1 | follow_up |
| loading | R9 is ptr_work_struct invalid negative access: off=-128 | 1 | css_free_rwork_fn |
| loading | R9 is ptr_work_struct invalid negative access: off=-224 | 1 | ext4_discard_work |
| loading | R9 is ptr_work_struct invalid negative access: off=-696 | 1 | virtnet_rx_dim_work |
| loading | R9 pointer &= pointer prohibited | 1 | sock_map_update_common |
| loading | R9 pointer arithmetic with <<= operator prohibited | 1 | rb_alloc_aux |
| loading | access beyond struct bpf_map at off 416 size 8 | 1 | arena_map_mmap |
| loading | access beyond struct bpf_map at off 516 size 4 | 1 | bpf_struct_ops_map_delete_elem |
| loading | access beyond struct callback_head at off 16 size 8 | 1 | posix_cpu_timers_work |
| loading | access beyond struct cgroup_subsys_state at off 212 size 4 | 1 | mem_cgroup_private_id_get_online |
| loading | access beyond struct cgroup_subsys_state at off 416 size 8 | 1 | mem_cgroup_css_reset |
| loading | access beyond struct device at off 1264 size 4 | 1 | pci_release_dev |
| loading | access beyond struct hlist_node at off 296 size 4 | 1 | find_inode_fast |
| loading | access beyond struct irq_work at off 80 size 4 | 1 | rb_wake_up_waiters |
| loading | access beyond struct list_head at off 1120 size 8 | 1 | netdev_rx_mode_work |
| loading | access beyond struct list_head at off 136 size 8 | 1 | device_shutdown |
| loading | access beyond struct list_head at off 156 size 4 | 1 | mark_mounts_for_expiry |
| loading | access beyond struct list_head at off 16 size 8 | 1 | workqueue_init_topology |
| loading | access beyond struct list_head at off 1720 size 8 | 1 | call_netdevice_register_net_notifiers |
| loading | access beyond struct list_head at off 232 size 4 | 1 | find_attach |
| loading | access beyond struct list_head at off 32 size 8 | 1 | acpi_turn_off_unused_power_resources |
| loading | access beyond struct list_head at off 44 size 4 | 1 | move_folios_to_lru |
| loading | access beyond struct list_head at off 840 size 4 | 1 | dev_getfirstbyhwtype |
| loading | access beyond struct list_head at off 984 size 4 | 1 | tcp_sk_exit_batch |
| loading | access beyond struct page at off 116 size 4 | 1 | bio_free_pages |
| loading | access beyond struct percpu_ref at off 72 size 4 | 1 | css_killed_ref_fn |
| loading | access beyond struct perf_event at off 2032 size 8 | 1 | bp_constraints_lock |
| loading | access beyond struct sigqueue at off 80 size 4 | 1 | __sigqueue_free |
| loading | access beyond struct sk_buff at off 208 size 4 | 1 | kfree_skbmem |
| loading | access beyond struct sock at off 768 size 8 | 1 | netlink_overrun |
| loading | access beyond struct sock at off 776 size 8 | 1 | unix_autobind |
| loading | access beyond struct sock at off 936 size 4 | 1 | scm_stat_add |
| loading | access beyond struct sock at off 944 size 8 | 1 | netlink_dump |
| loading | access beyond struct timer_list at off 40 size 4 | 1 | entropy_timer |
| loading | access beyond struct timer_list at off 44 size 4 | 1 | ip_expire |
| loading | access beyond struct work_struct at off 32 size 8 | 1 | flush_to_ldisc |
| loading | access beyond struct work_struct at off 64 size 8 | 1 | rht_deferred_worker |
| loading | access beyond the end of member id (mend:4) in struct cacheinfo with off 0 size 8 | 1 | detect_cache_attributes |
| loading | arg#0 pointer type STRUCT folio must point to scalar, or struct with scalar | 1 | ext4_dirty_journalled_data |
| loading | arg#0 pointer type STRUCT irq_data must point to scalar, or struct with scalar | 1 | hpet_clkevt_msi_resume |
| loading | arg#0 pointer type STRUCT ns_common must point to scalar, or struct with scalar | 1 | nsfs_evict |
| loading | arg#0 pointer type STRUCT prog_test_ref_kfunc must point to scalar, or struct with scalar | 1 | bpf_kfunc_call_test_release_dtor |
| loading | arg#0 reference type('UNKNOWN (anon)') candidate matching error: -22 | 1 | bpf_iter_init_seq_net |
| loading | arg#1 reference type('STRUCT console') is ambiguous | 1 | show_console_dev |
| loading | arg#1 reference type('STRUCT irq_info') is ambiguous | 1 | serial8250_interrupt |
| loading | arg#2 has pointer tag, but is not a pointer type | 1 | check_cand_cache |
| loading | arg#3 has pointer tag, but is not a pointer type | 1 | adjust_scalar_min_max_vals |
| loading | cannot access ptr member cgroup with moff 0 in struct cgroup_subsys_state with off 0 size 4 | 1 | online_css |
| loading | cannot access ptr member dev with moff 0 in struct in_device with off 0 size 4 | 1 | ip_ma_put |
| loading | cannot access ptr member host with moff 0 in struct address_space with off 0 size 4 | 1 | dup_mmap |
| loading | cannot access ptr member net with moff 0 in struct (anon) with off 0 size 4 | 1 | arp_constructor |
| loading | cannot access ptr member next with moff 0 in struct callback_head with off 0 size 4 | 1 | detach_task_ctx_data |
| loading | cannot access ptr member next with moff 0 in struct hlist_node with off 0 size 4 | 1 | arp_req_set |
| loading | cannot access ptr member node with moff 0 in struct srcu_usage with off 0 size 4 | 1 | srcu_barrier_one_cpu |
| loading | cannot access ptr member ops with moff 0 in struct fsnotify_group with off 0 size 4 | 1 | fsnotify_put_mark_wake |
| loading | cannot access ptr member pprev with moff 8 in struct hlist_node with off 8 size 4 | 1 | get_proc_net |
| loading | cannot access ptr member prev with moff 8 in struct list_head with off 8 size 4 | 1 | css_task_iter_advance |
| loading | cannot access ptr member root with moff 0 in struct anon_vma with off 0 size 4 | 1 | anon_vma_fork |
| loading | cannot access ptr member subsys with moff 0 in struct css_set with off 0 size 4 | 1 | copy_cgroup_ns |
| loading | cannot access ptr member t_journal with moff 0 in struct transaction_s with off 0 size 4 | 1 | __jbd2_journal_unreserve_handle |
| loading | dereference of modified percpu_ptr_ ptr R1 off=256 disallowed | 1 | fixup_irqs |
| loading | infinite loop detected at insn 1082 | 1 | early_root_info_init |
| loading | infinite loop detected at insn 1090 | 1 | amd_postcore_init |
| loading | infinite loop detected at insn 1093 | 1 | __initstub__kmod_amd_bus__343_412_amd_postcore_init2 |
| loading | infinite loop detected at insn 110 | 1 | tracing_wait_pipe |
| loading | infinite loop detected at insn 118 | 1 | acpi_power_off_list |
| loading | infinite loop detected at insn 121 | 1 | acpi_power_on_list |
| loading | infinite loop detected at insn 13 | 1 | locks_dump_ctx_list |
| loading | infinite loop detected at insn 214 | 1 | acpi_enable_wakeup_device_power |
| loading | infinite loop detected at insn 221 | 1 | acpi_power_get_inferred_state |
| loading | infinite loop detected at insn 228 | 1 | show_all_workqueues |
| loading | infinite loop detected at insn 49 | 1 | seq_buf_do_printk |
| loading | infinite loop detected at insn 52 | 1 | setup_boot_kprobe_events |
| loading | infinite loop detected at insn 62 | 1 | tcp_recv_skb |
| loading | infinite loop detected at insn 663 | 1 | tcp_recvmsg_locked |
| loading | infinite loop detected at insn 69 | 1 | syscore_shutdown |
| loading | infinite loop detected at insn 73 | 1 | dequeue_signal |
| loading | infinite loop detected at insn 93 | 1 | fprop_fraction_percpu |
| loading | invalid access to map value, value_size=1 off=1 size=1 | 1 | perf_trace_net_dev_xmit_timeout |
| loading | invalid access to memory, mem_size=1 off=24 size=4 | 1 | bpf_core_calc_field_relo |
| loading | invalid access to memory, mem_size=1 off=24 size=8 | 1 | wrmsr_unchecked_emit |
| loading | invalid access to memory, mem_size=1 off=3 size=1 | 1 | resources_store |
| loading | invalid access to memory, mem_size=1 off=5 size=1 | 1 | mac_address_string |
| loading | invalid access to memory, mem_size=1 off=5 size=8 | 1 | window_open_emit |
| loading | invalid access to memory, mem_size=1 off=511 size=1 | 1 | lookup_symbol_name |
| loading | invalid access to memory, mem_size=1 off=8 size=4 | 1 | scan_containers |
| loading | invalid access to memory, mem_size=112 off=112 size=8 | 1 | free_instance |
| loading | invalid access to memory, mem_size=112 off=192 size=8 | 1 | bpf_skb_copy |
| loading | invalid access to memory, mem_size=12 off=16 size=2 | 1 | ext4_cache_extents |
| loading | invalid access to memory, mem_size=12 off=16 size=8 | 1 | btf_enum64_show |
| loading | invalid access to memory, mem_size=12 off=20 size=4 | 1 | check_zero_holes |
| loading | invalid access to memory, mem_size=128 off=128 size=8 | 1 | lock_get_status |
| loading | invalid access to memory, mem_size=128 off=142 size=1 | 1 | fib_nh_match |
| loading | invalid access to memory, mem_size=128 off=492 size=2 | 1 | netlink_autobind |
| loading | invalid access to memory, mem_size=128 off=704 size=8 | 1 | kernel_accept |
| loading | invalid access to memory, mem_size=1280 off=1280 size=8 | 1 | set_tlb_ubc_flush_pending |
| loading | invalid access to memory, mem_size=13 off=24 size=8 | 1 | acpi_ev_pci_config_region_setup |
| loading | invalid access to memory, mem_size=136 off=172 size=4 | 1 | ipv4_mtu |
| loading | invalid access to memory, mem_size=144 off=-64 size=8 | 1 | mod_lruvec_state |
| loading | invalid access to memory, mem_size=144 off=208 size=8 | 1 | shm_try_destroy_orphaned |
| loading | invalid access to memory, mem_size=15 off=32 size=8 | 1 | acpi_ev_notify_dispatch |
| loading | invalid access to memory, mem_size=157 off=320 size=8 | 1 | arp_seq_show |
| loading | invalid access to memory, mem_size=16 off=-2 size=1 | 1 | ip_options_undo |
| loading | invalid access to memory, mem_size=16 off=-8 size=8 | 1 | node_pull_suffix |
| loading | invalid access to memory, mem_size=16 off=0 size=4088 | 1 | bpf_iter_bits_new |
| loading | invalid access to memory, mem_size=16 off=32 size=2 | 1 | rtnl_calcit |
| loading | invalid access to memory, mem_size=16 off=32 size=8 | 1 | intel_pmu_lbr_restore |
| loading | invalid access to memory, mem_size=160 off=160 size=1 | 1 | ext4_inode_csum |
| loading | invalid access to memory, mem_size=160 off=160 size=8 | 1 | workqueue_sysfs_register |
| loading | invalid access to memory, mem_size=160 off=184 size=8 | 1 | sg_pool_alloc |
| loading | invalid access to memory, mem_size=168 off=176 size=8 | 1 | sysvipc_msg_proc_show |
| loading | invalid access to memory, mem_size=176 off=176 size=8 | 1 | sysvipc_shm_proc_show |
| loading | invalid access to memory, mem_size=176 off=224 size=8 | 1 | probes_profile_seq_show |
| loading | invalid access to memory, mem_size=19 off=27 size=8 | 1 | pnpacpi_parse_allocated_vendor |
| loading | invalid access to memory, mem_size=2 off=3 size=1 | 1 | perf_tp_event |
| loading | invalid access to memory, mem_size=2 off=4 size=4 | 1 | __inet_bind |
| loading | invalid access to memory, mem_size=2 off=5 size=1 | 1 | __static_call_validate |
| loading | invalid access to memory, mem_size=2 off=56 size=8 | 1 | ptype_seq_next |
| loading | invalid access to memory, mem_size=20 off=16 size=8 | 1 | fib_netdev_event |
| loading | invalid access to memory, mem_size=200 off=244 size=4 | 1 | tcp_v4_reqsk_send_ack |
| loading | invalid access to memory, mem_size=208 off=416 size=4 | 1 | skb_still_in_host_queue |
| loading | invalid access to memory, mem_size=2096 off=2104 size=8 | 1 | acpi_mp_setup_reset |
| loading | invalid access to memory, mem_size=21 off=21 size=4 | 1 | pnpacpi_parse_ext_irq_option |
| loading | invalid access to memory, mem_size=2112 off=2112 size=8 | 1 | net_failover_select_queue |
| loading | invalid access to memory, mem_size=2112 off=2120 size=8 | 1 | net_failover_slave_pre_register |
| loading | invalid access to memory, mem_size=2112 off=2156 size=2 | 1 | virtnet_stats |
| loading | invalid access to memory, mem_size=2112 off=2158 size=2 | 1 | virtnet_xsk_wakeup |
| loading | invalid access to memory, mem_size=2112 off=2392 size=8 | 1 | virtnet_get_base_stats |
| loading | invalid access to memory, mem_size=224 off=228 size=4 | 1 | blk_mq_get_hctx_node |
| loading | invalid access to memory, mem_size=2344872 off=2345576 size=4 | 1 | mark_fastcall_patterns |
| loading | invalid access to memory, mem_size=2344872 off=2345632 size=4 | 1 | check_abnormal_return |
| loading | invalid access to memory, mem_size=24 off=24 size=1 | 1 | ovl_get_index_name_fh |
| loading | invalid access to memory, mem_size=24 off=32 size=8 | 1 | acpi_eval_osc |
| loading | invalid access to memory, mem_size=24 off=48 size=4 | 1 | vfs_dedupe_file_range |
| loading | invalid access to memory, mem_size=24 off=620 size=4 | 1 | perf_event_groups_first |
| loading | invalid access to memory, mem_size=256 off=-108 size=4 | 1 | remove_entity_load_avg |
| loading | invalid access to memory, mem_size=256 off=256 size=1 | 1 | reserve_mem_find_by_name_nolock |
| loading | invalid access to memory, mem_size=256 off=256 size=4 | 1 | hpet_clkevt_set_state_periodic |
| loading | invalid access to memory, mem_size=256 off=256 size=8 | 1 | __mem_cgroup_uncharge_folios |
| loading | invalid access to memory, mem_size=256 off=280 size=8 | 1 | count_semcnt |
| loading | invalid access to memory, mem_size=2592 off=2592 size=1 | 1 | alloc_uevent_skb |
| loading | invalid access to memory, mem_size=272 off=272 size=8 | 1 | rb_free |
| loading | invalid access to memory, mem_size=28 off=28 size=4 | 1 | __secure_computing |
| loading | invalid access to memory, mem_size=304 off=304 size=1 | 1 | pnp_fixup_device |
| loading | invalid access to memory, mem_size=312 off=312 size=8 | 1 | invoke_bpf |
| loading | invalid access to memory, mem_size=3136 off=3332 size=4 | 1 | univ8250_console_match |
| loading | invalid access to memory, mem_size=3136 off=3432 size=4 | 1 | serial8250_register_ports |
| loading | invalid access to memory, mem_size=3136 off=3480 size=8 | 1 | serial8250_remove |
| loading | invalid access to memory, mem_size=32 off=200 size=8 | 1 | mnt_may_suid |
| loading | invalid access to memory, mem_size=320 off=376 size=8 | 1 | sysvipc_sem_proc_show |
| loading | invalid access to memory, mem_size=336 off=336 size=4 | 1 | array_map_mem_usage |
| loading | invalid access to memory, mem_size=336 off=352 size=4 | 1 | stack_map_mem_usage |
| loading | invalid access to memory, mem_size=336 off=360 size=8 | 1 | sock_map_link |
| loading | invalid access to memory, mem_size=336 off=372 size=4 | 1 | dev_map_mem_usage |
| loading | invalid access to memory, mem_size=336 off=400 size=4 | 1 | operations_memory |
| loading | invalid access to memory, mem_size=336 off=440 size=8 | 1 | trie_mem_usage |
| loading | invalid access to memory, mem_size=336 off=516 size=4 | 1 | bpf_map_copy_value |
| loading | invalid access to memory, mem_size=336 off=824 size=4 | 1 | htab_map_mem_usage |
| loading | invalid access to memory, mem_size=352 off=352 size=1 | 1 | ethtool_str_to_medium |
| loading | invalid access to memory, mem_size=36 off=36 size=1 | 1 | acpi_ut_verify_checksum |
| loading | invalid access to memory, mem_size=4 off=16 size=8 | 1 | __wrmsr_on_cpu |
| loading | invalid access to memory, mem_size=4 off=4 size=2 | 1 | fib_gw_from_via |
| loading | invalid access to memory, mem_size=4 off=8 size=1 | 1 | rtnl_validate_mdb_entry_del_bulk |
| loading | invalid access to memory, mem_size=4 off=8 size=4 | 1 | ring_buffer_event_data |
| loading | invalid access to memory, mem_size=4 off=8 size=8 | 1 | devm_irq_match |
| loading | invalid access to memory, mem_size=4672 off=4672 size=8 | 1 | set_pgdat_percpu_threshold |
| loading | invalid access to memory, mem_size=48 off=48 size=1 | 1 | save_microcode_patch |
| loading | invalid access to memory, mem_size=48 off=64 size=4 | 1 | traceprobe_define_arg_fields |
| loading | invalid access to memory, mem_size=48 off=72 size=8 | 1 | trace_probe_match_command_args |
| loading | invalid access to memory, mem_size=48 off=96 size=8 | 1 | trace_probe_compare_arg_type |
| loading | invalid access to memory, mem_size=480 off=-152 size=8 | 1 | pci_dma_configure |
| loading | invalid access to memory, mem_size=480 off=-16 size=8 | 1 | platform_uevent |
| loading | invalid access to memory, mem_size=480 off=1256 size=4 | 1 | msi_mode_show |
| loading | invalid access to memory, mem_size=496 off=1088 size=8 | 1 | sk_busy_loop_end |
| loading | invalid access to memory, mem_size=5 off=5 size=1 | 1 | pnpacpi_parse_dma_option |
| loading | invalid access to memory, mem_size=512 off=512 size=8 | 1 | __trace_early_add_events |
| loading | invalid access to memory, mem_size=536 off=-224 size=4 | 1 | ext4_get_branch |
| loading | invalid access to memory, mem_size=536 off=-40 size=8 | 1 | ext4_update_inode_size |
| loading | invalid access to memory, mem_size=536 off=-48 size=8 | 1 | proc_lookup |
| loading | invalid access to memory, mem_size=536 off=-648 size=8 | 1 | blkdev_iomap_begin |
| loading | invalid access to memory, mem_size=536 off=-656 size=8 | 1 | bd_yield_claim |
| loading | invalid access to memory, mem_size=536 off=536 size=8 | 1 | ext4_block_zero_eof |
| loading | invalid access to memory, mem_size=536 off=616 size=8 | 1 | ext4_es_cache_extent |
| loading | invalid access to memory, mem_size=536 off=672 size=8 | 1 | ext4_da_get_block_prep |
| loading | invalid access to memory, mem_size=536 off=688 size=8 | 1 | __remove_pending |
| loading | invalid access to memory, mem_size=536 off=764 size=4 | 1 | ext4_set_iomap |
| loading | invalid access to memory, mem_size=536 off=772 size=4 | 1 | ext4_get_projid |
| loading | invalid access to memory, mem_size=576 off=728 size=8 | 1 | unix_seq_show |
| loading | invalid access to memory, mem_size=6 off=-8 size=8 | 1 | fib_trie_seq_show |
| loading | invalid access to memory, mem_size=64 off=104 size=4 | 1 | vp_active_vq |
| loading | invalid access to memory, mem_size=64 off=64 size=4 | 1 | pcpu_dump_alloc_info |
| loading | invalid access to memory, mem_size=64 off=96 size=8 | 1 | dev_uevent_filter |
| loading | invalid access to memory, mem_size=728 off=1116 size=4 | 1 | tcp_delack_max |
| loading | invalid access to memory, mem_size=728 off=1136 size=8 | 1 | tcp_tso_segs |
| loading | invalid access to memory, mem_size=728 off=1144 size=8 | 1 | tcp_mtu_to_mss |
| loading | invalid access to memory, mem_size=728 off=1336 size=4 | 1 | tcp_get_info |
| loading | invalid access to memory, mem_size=728 off=1368 size=4 | 1 | tcp_current_mss |
| loading | invalid access to memory, mem_size=728 off=1390 size=1 | 1 | tcp_openreq_init_rwin |
| loading | invalid access to memory, mem_size=728 off=2196 size=4 | 1 | tcp_set_keepalive |
| loading | invalid access to memory, mem_size=728 off=740 size=2 | 1 | ip_build_and_send_pkt |
| loading | invalid access to memory, mem_size=728 off=744 size=8 | 1 | inet_csk_rebuild_route |
| loading | invalid access to memory, mem_size=728 off=760 size=8 | 1 | netlink_sock_destruct |
| loading | invalid access to memory, mem_size=728 off=761 size=1 | 1 | udp_unicast_rcv_skb |
| loading | invalid access to memory, mem_size=728 off=776 size=4 | 1 | inet_sk_get_local_port_range |
| loading | invalid access to memory, mem_size=728 off=952 size=4 | 1 | unix_inq_len |
| loading | invalid access to memory, mem_size=8 off=-8 size=8 | 1 | argv_free |
| loading | invalid access to memory, mem_size=8 off=1 size=8 | 1 | __bitmap_shift_left |
| loading | invalid access to memory, mem_size=8 off=12 size=4 | 1 | print_bpf_insn |
| loading | invalid access to memory, mem_size=8 off=120 size=8 | 1 | ip_tunnel_netlink_encap_parms |
| loading | invalid access to memory, mem_size=8 off=248 size=8 | 1 | rtnl_create_link |
| loading | invalid access to memory, mem_size=8 off=4 size=8 | 1 | acpi_parse_lapic_addr_ovr |
| loading | invalid access to memory, mem_size=8 off=40 size=8 | 1 | __nh_valid_dump_req |
| loading | invalid access to memory, mem_size=8 off=8 size=2 | 1 | acpi_parse_int_src_ovr |
| loading | invalid access to memory, mem_size=80 off=104 size=8 | 1 | bpf_tracing_link_show_fdinfo |
| loading | invalid access to memory, mem_size=80 off=252 size=4 | 1 | setup_xstate_cache |
| loading | invalid access to memory, mem_size=80 off=80 size=4 | 1 | irq_create_of_mapping |
| loading | invalid access to memory, mem_size=8192 off=8196 size=1 | 1 | find_isa_irq_pin |
| loading | invalid access to memory, mem_size=8224 off=8224 size=1 | 1 | acpi_pnp_match |
| loading | invalid access to memory, mem_size=848 off=-8 size=4 | 1 | m_show |
| loading | invalid access to memory, mem_size=88 off=88 size=8 | 1 | show_map |
| loading | invalid access to memory, mem_size=9 off=16 size=8 | 1 | acpi_get_parent |
| loading | invalid access to memory, mem_size=9 off=32 size=8 | 1 | acpi_get_next_object |
| loading | invalid access to memory, mem_size=94 off=112 size=8 | 1 | vring_interrupt |
| loading | invalid access to memory, mem_size=96 off=1008 size=8 | 1 | bpf_prog_mark_insn_arrays_ready |
| loading | invalid access to memory, mem_size=96 off=96 size=8 | 1 | bpf_prog_calc_tag |
| loading | invalid func unknown#1144 | 1 | amd_get_event_constraints_f15h |
| loading | invalid func unknown#1168 | 1 | __pi___startup_64 |
| loading | invalid func unknown#1248 | 1 | memremap |
| loading | invalid func unknown#1320 | 1 | ret_from_fork |
| loading | invalid func unknown#1512 | 1 | crash_nmi_callback |
| loading | invalid func unknown#1592 | 1 | ethtool_get_features |
| loading | invalid func unknown#1680 | 1 | bad_area_access_error |
| loading | invalid func unknown#1760 | 1 | do_syscall_64 |
| loading | invalid func unknown#2312 | 1 | tcp_zerocopy_receive |
| loading | invalid func unknown#2336 | 1 | mem_cgroup_css_online |
| loading | invalid func unknown#2392 | 1 | exc_page_fault |
| loading | invalid func unknown#2928 | 1 | x64_setup_rt_frame |
| loading | invalid func unknown#2976 | 1 | elf_load |
| loading | invalid func unknown#3168 | 1 | exc_device_not_available |
| loading | invalid func unknown#3264 | 1 | generic_map_delete_batch |
| loading | invalid func unknown#3344 | 1 | xfpregs_set |
| loading | invalid func unknown#3432 | 1 | __x64_sys_capget |
| loading | invalid func unknown#3440 | 1 | netlink_getsockopt |
| loading | invalid func unknown#3736 | 1 | generic_map_update_batch |
| loading | invalid func unknown#4056 | 1 | exit_robust_list |
| loading | invalid func unknown#4192 | 1 | copy_fid_info_to_user |
| loading | invalid func unknown#4288 | 1 | genl_register_family |
| loading | invalid func unknown#4312 | 1 | __x64_sys_sched_getattr |
| loading | invalid func unknown#472 | 1 | sock_map_link_update_prog |
| loading | invalid func unknown#5208 | 1 | ptrace_request |
| loading | invalid func unknown#5264 | 1 | fanotify_read |
| loading | invalid func unknown#5392 | 1 | perf_read |
| loading | invalid func unknown#584 | 1 | __pi_startup_64_setup_gdt_idt |
| loading | invalid func unknown#6464 | 1 | ethtool_rxnfc_copy_to_user |
| loading | invalid func unknown#6784 | 1 | madvise_vma_behavior |
| loading | invalid read from stack R1 off=-53 size=255 | 1 | smp_text_poke_quiescent_transaction |
| loading | invalid read from stack R2 off=0 size=4 | 1 | btf_parse_fields |
| loading | invalid read from stack R2 off=30 size=2 | 1 | intel_pmu_drain_arch_pebs |
| loading | invalid read from stack R3 off=0 size=1 | 1 | record_print_text |
| loading | invalid read from stack R4 off=0 size=1 | 1 | proc_put_long |
| loading | invalid read from stack R4 off=0 size=8 | 1 | inet_getpeer |
| loading | invalid read from stack R5 off=0 size=1 | 1 | x86_pmu_add |
| loading | invalid read from stack R6 off=0 size=8 | 1 | truncate_inode_pages_range |
| loading | invalid read from stack R6 off=72 size=8 | 1 | bus_sort_breadthfirst |
| loading | invalid read from stack R9 off=8 size=1 | 1 | print_reg_state |
| loading | invalid read from stack R9 off=8 size=4 | 1 | init_memory_mapping |
| loading | invalid variable-offset read from stack R3 var_off=(0x0; 0xfffffffffffffff8) off=0 size=8 | 1 | udp_lib_get_port |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffff8) off=0 size=8 | 1 | acpi_ds_create_operands |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffffe) off=0 size=2 | 1 | zlib_inflate_table |
| loading | invalid write to stack R0 off=0 size=1 | 1 | dev_map_hash_update_elem |
| loading | invalid write to stack R0 off=0 size=4 | 1 | irq_domain_xlate_twocell |
| loading | invalid write to stack R2 off=0 size=1 | 1 | hvc_console_print |
| loading | invalid write to stack R2 off=0 size=8 | 1 | aa_pivotroot |
| loading | invalid write to stack R4 off=0 size=1 | 1 | sock_sendmsg |
| loading | invalid write to stack R5 off=0 size=1 | 1 | cpu_map_update_elem |
| loading | invalid write to stack R5 off=7 size=1 | 1 | netdev_nl_page_pool_get_doit |
| loading | invalid write to stack R6 off=0 size=4 | 1 | irq_domain_xlate_twothreecell |
| loading | math between mem_or_null pointer and 2147483648 is not allowed | 1 | pgd_free |
| loading | math between mem_or_null pointer and 2305843009213693951 is not allowed | 1 | rcu_barrier_handler |
| loading | math between percpu_mem pointer and -2109386752 is not allowed | 1 | free_percpu |
| loading | math between rdonly_mem pointer and 2147483648 is not allowed | 1 | early_ioremap_init |
| loading | math between trusted_ptr_ pointer and 2147483648 is not allowed | 1 | arch_setup_zero_pages |
| loading | mem pointer offset -4294967295 is not allowed | 1 | bio_free |
| loading | misaligned access off (0x0; 0x7fffffff)+0 size 4 | 1 | __bpf_obj_drop_impl |
| loading | misaligned access off 0+39 size 4 | 1 | folio_get_anon_vma |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_destroy | 1 | kmem_cache_iter_seq_stop |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_next | 1 | kmem_cache_iter_seq_next |
| loading | rdonly_mem pointer offset -4294967294 is not allowed | 1 | inflate_fast |
| loading | recursive call from ___pskb_trim() to ___pskb_trim() | 1 | ___pskb_trim |
| loading | recursive call from __aa_labelset_update_subtree() to __aa_labelset_update_subtree() | 1 | __aa_labelset_update_subtree |
| loading | recursive call from __aafs_ns_mkdir() to __aafs_ns_mkdir() | 1 | __aafs_ns_mkdir |
| loading | recursive call from __aafs_ns_rmdir() to __aafs_ns_rmdir() | 1 | __aafs_ns_rmdir |
| loading | recursive call from __aafs_profile_mkdir() to __aafs_profile_mkdir() | 1 | __aafs_profile_mkdir |
| loading | recursive call from __aafs_profile_rmdir() to __aafs_profile_rmdir() | 1 | __aafs_profile_rmdir |
| loading | recursive call from __bpf_core_types_are_compat() to __bpf_core_types_are_compat() | 1 | __bpf_core_types_are_compat |
| loading | recursive call from __bpf_core_types_match() to __bpf_core_types_match() | 1 | __bpf_core_types_match |
| loading | recursive call from __btf_type_is_scalar_struct() to __btf_type_is_scalar_struct() | 1 | __btf_type_is_scalar_struct |
| loading | recursive call from __change_page_attr_set_clr() to __change_page_attr_set_clr() | 1 | __change_page_attr_set_clr |
| loading | recursive call from __free_slab() to kfree() | 1 | kfree |
| loading | recursive call from __fw_devlink_link_to_suppliers() to __fw_devlink_link_to_suppliers() | 1 | __fw_devlink_link_to_suppliers |
| loading | recursive call from __fw_devlink_pickup_dangling_consumers() to __fw_devlink_pickup_dangling_consumers() | 1 | __fw_devlink_pickup_dangling_consumers |
| loading | recursive call from __fw_devlink_relax_cycles() to __fw_devlink_relax_cycles() | 1 | __fw_devlink_relax_cycles |
| loading | recursive call from __irq_domain_activate_irq() to __irq_domain_activate_irq() | 1 | __irq_domain_activate_irq |
| loading | recursive call from __netdev_update_features() to __netdev_update_features() | 1 | __netdev_update_features |
| loading | recursive call from __pci_bus_assign_resources() to __pci_bus_assign_resources() | 1 | __pci_bus_assign_resources |
| loading | recursive call from __pci_bus_lock() to __pci_bus_lock() | 1 | __pci_bus_lock |
| loading | recursive call from __pci_bus_trylock() to __pci_bus_trylock() | 1 | __pci_bus_trylock |
| loading | recursive call from __pci_bus_unlock() to __pci_bus_unlock() | 1 | __pci_bus_unlock |
| loading | recursive call from __pci_walk_bus() to __pci_walk_bus() | 1 | __pci_walk_bus |
| loading | recursive call from __pci_walk_bus_reverse() to __pci_walk_bus_reverse() | 1 | __pci_walk_bus_reverse |
| loading | recursive call from __pskb_pull_tail() to __pskb_pull_tail() | 1 | __pskb_pull_tail |
| loading | recursive call from __release_child_resources() to __release_child_resources() | 1 | __release_child_resources |
| loading | recursive call from __replace_profile() to __replace_profile() | 1 | __replace_profile |
| loading | recursive call from __seccomp_filter() to __seccomp_filter() | 1 | __seccomp_filter |
| loading | recursive call from __skb_to_sgvec() to __skb_to_sgvec() | 1 | __skb_to_sgvec |
| loading | recursive call from __sprint_symbol() to vsnprintf() | 1 | vsnprintf |
| loading | recursive call from acpi_destroy_nondev_subnodes() to acpi_destroy_nondev_subnodes() | 1 | acpi_destroy_nondev_subnodes |
| loading | recursive call from acpi_ex_do_debug_object() to acpi_ex_do_debug_object() | 1 | acpi_ex_do_debug_object |
| loading | recursive call from acpi_expose_nondev_subnodes() to acpi_expose_nondev_subnodes() | 1 | acpi_expose_nondev_subnodes |
| loading | recursive call from acpi_hide_nondev_subnodes() to acpi_hide_nondev_subnodes() | 1 | acpi_hide_nondev_subnodes |
| loading | recursive call from acpi_tie_nondev_subnodes() to acpi_tie_nondev_subnodes() | 1 | acpi_tie_nondev_subnodes |
| loading | recursive call from acpi_untie_nondev_subnodes() to acpi_untie_nondev_subnodes() | 1 | acpi_untie_nondev_subnodes |
| loading | recursive call from acpi_ut_copy_eobject_to_iobject() to acpi_ut_copy_eobject_to_iobject() | 1 | acpi_ut_copy_eobject_to_iobject |
| loading | recursive call from bpf_native_classes() to bpf_native_classes() | 1 | bpf_native_classes |
| loading | recursive call from btf_find_by_name_kind() to btf_find_by_name_kind() | 1 | btf_find_by_name_kind |
| loading | recursive call from btf_find_field_one() to btf_find_struct_field() | 1 | btf_find_struct_field |
| loading | recursive call from btf_integer_return_mask() to btf_integer_return_mask() | 1 | btf_integer_return_mask |
| loading | recursive call from btf_native_scalar_storage() to btf_native_scalar_storage() | 1 | btf_native_scalar_storage |
| loading | recursive call from clobber_stack_argument() to clobber_stack_argument() | 1 | clobber_stack_argument |
| loading | recursive call from device_is_dependent() to device_is_dependent() | 1 | device_is_dependent |
| loading | recursive call from device_reorder_to_tail() to device_reorder_to_tail() | 1 | device_reorder_to_tail |
| loading | recursive call from do_clear_cpu_cap() to do_clear_cpu_cap() | 1 | do_clear_cpu_cap |
| loading | recursive call from drop_sysctl_table() to drop_sysctl_table() | 1 | drop_sysctl_table |
| loading | recursive call from emit_bpf_dispatcher() to emit_bpf_dispatcher() | 1 | emit_bpf_dispatcher |
| loading | recursive call from entry_create_dir() to entry_create_dir() | 1 | entry_create_dir |
| loading | recursive call from entry_free() to entry_free() | 1 | entry_free |
| loading | recursive call from entry_remove_dir() to entry_remove_dir() | 1 | entry_remove_dir |
| loading | recursive call from ep_get_upwards_depth_proc() to ep_get_upwards_depth_proc() | 1 | ep_get_upwards_depth_proc |
| loading | recursive call from ep_loop_check_proc() to ep_loop_check_proc() | 1 | ep_loop_check_proc |
| loading | recursive call from eventfs_remove_rec() to eventfs_remove_rec() | 1 | eventfs_remove_rec |
| loading | recursive call from ext4_free_branches() to ext4_free_branches() | 1 | ext4_free_branches |
| loading | recursive call from find_css_set() to find_css_set() | 1 | find_css_set |
| loading | recursive call from fw_devlink_parse_fwtree() to fw_devlink_parse_fwtree() | 1 | fw_devlink_parse_fwtree |
| loading | recursive call from fw_devlink_purge_absent_suppliers() to fw_devlink_purge_absent_suppliers() | 1 | fw_devlink_purge_absent_suppliers |
| loading | recursive call from fwnode_graph_get_next_endpoint() to fwnode_graph_get_next_endpoint() | 1 | fwnode_graph_get_next_endpoint |
| loading | recursive call from genradix_free_recurse() to genradix_free_recurse() | 1 | genradix_free_recurse |
| loading | recursive call from insert_header() to insert_header() | 1 | insert_header |
| loading | recursive call from kernfs_put() to kernfs_put() | 1 | kernfs_put |
| loading | recursive call from nested_table_free() to nested_table_free() | 1 | nested_table_free |
| loading | recursive call from netif_get_port_parent_id() to netif_get_port_parent_id() | 1 | netif_get_port_parent_id |
| loading | recursive call from ovl_workdir_cleanup() to ovl_workdir_cleanup() | 1 | ovl_workdir_cleanup |
| loading | recursive call from pci_bridge_d3_update() to pci_bridge_d3_update() | 1 | pci_bridge_d3_update |
| loading | recursive call from pci_bus_add_devices() to pci_bus_add_devices() | 1 | pci_bus_add_devices |
| loading | recursive call from pci_bus_allocate_dev_resources() to pci_bus_allocate_dev_resources() | 1 | pci_bus_allocate_dev_resources |
| loading | recursive call from pci_bus_allocate_resources() to pci_bus_allocate_resources() | 1 | pci_bus_allocate_resources |
| loading | recursive call from pci_bus_distribute_available_resources() to pci_bus_distribute_available_resources() | 1 | pci_bus_distribute_available_resources |
| loading | recursive call from pci_bus_dump_resources() to pci_bus_dump_resources() | 1 | pci_bus_dump_resources |
| loading | recursive call from pci_bus_get_depth() to pci_bus_get_depth() | 1 | pci_bus_get_depth |
| loading | recursive call from pci_bus_max_busnr() to pci_bus_max_busnr() | 1 | pci_bus_max_busnr |
| loading | recursive call from pci_bus_release_bridge_resources() to pci_bus_release_bridge_resources() | 1 | pci_bus_release_bridge_resources |
| loading | recursive call from pci_bus_resettable() to pci_bus_resettable() | 1 | pci_bus_resettable |
| loading | recursive call from pci_bus_restore_locked() to pci_bus_restore_locked() | 1 | pci_bus_restore_locked |
| loading | recursive call from pci_bus_save_and_disable_locked() to pci_bus_save_and_disable_locked() | 1 | pci_bus_save_and_disable_locked |
| loading | recursive call from pci_do_find_bus() to pci_do_find_bus() | 1 | pci_do_find_bus |
| loading | recursive call from pci_enable_bridge() to pci_enable_bridge() | 1 | pci_enable_bridge |
| loading | recursive call from pci_remove_bus_device() to pci_remove_bus_device() | 1 | pci_remove_bus_device |
| loading | recursive call from pci_root_bus_distribute_available_resources() to pci_root_bus_distribute_available_resources() | 1 | pci_root_bus_distribute_available_resources |
| loading | recursive call from pci_stop_bus_device() to pci_stop_bus_device() | 1 | pci_stop_bus_device |
| loading | recursive call from pci_vc_do_save_buffer() to pci_vc_do_save_buffer() | 1 | pci_vc_do_save_buffer |
| loading | recursive call from pcibios_allocate_bus_resources() to pcibios_allocate_bus_resources() | 1 | pcibios_allocate_bus_resources |
| loading | recursive call from pcibios_allocate_resources() to pcibios_allocate_resources() | 1 | pcibios_allocate_resources |
| loading | recursive call from pcibios_allocate_rom_resources() to pcibios_allocate_rom_resources() | 1 | pcibios_allocate_rom_resources |
| loading | recursive call from pskb_carve() to pskb_carve() | 1 | pskb_carve |
| loading | recursive call from put_css_set_locked() to put_css_set_locked() | 1 | put_css_set_locked |
| loading | recursive call from put_ctx() to put_ctx() | 1 | put_ctx |
| loading | recursive call from resize() to replace() | 1 | replace |
| loading | recursive call from reverse_path_check_proc() to reverse_path_check_proc() | 1 | reverse_path_check_proc |
| loading | recursive call from ring_buffer_wake_waiters() to ring_buffer_wake_waiters() | 1 | ring_buffer_wake_waiters |
| loading | recursive call from set_pcie_cxl() to set_pcie_cxl() | 1 | set_pcie_cxl |
| loading | recursive call from skb_checksum() to skb_checksum() | 1 | skb_checksum |
| loading | recursive call from skb_copy_and_csum_bits() to skb_copy_and_csum_bits() | 1 | skb_copy_and_csum_bits |
| loading | recursive call from skb_copy_bits() to skb_copy_bits() | 1 | skb_copy_bits |
| loading | recursive call from skb_copy_datagram_from_iter() to skb_copy_datagram_from_iter() | 1 | skb_copy_datagram_from_iter |
| loading | recursive call from skb_dump() to skb_dump() | 1 | skb_dump |
| loading | recursive call from skb_store_bits() to skb_store_bits() | 1 | skb_store_bits |
| loading | recursive call from sysctl_print_dir() to sysctl_print_dir() | 1 | sysctl_print_dir |
| loading | recursive call from unix_release_sock() to unix_release_sock() | 1 | unix_release_sock |
| loading | recursive call from update_children() to update_children() | 1 | update_children |
| loading | recursive call from xlate_dir() to xlate_dir() | 1 | xlate_dir |
| loading | same insn cannot be used with different pointers (rcu_untrusted_ptr_ vs rcu_untrusted_ptr_) | 1 | unregister_ftrace_export |
| loading | sleepable global function bpf_raw_tp_link_attach() called in non-sleepable prog | 1 | bpf_raw_tracepoint_open |
| loading | sleepable global function copy_clone_args_from_user() called in non-sleepable prog | 1 | __x64_sys_clone3 |
| loading | sleepable global function copy_strings() called in non-sleepable prog | 1 | do_execveat_common |
| loading | sleepable global function do_semtimedop() called in non-sleepable prog | 1 | __x64_sys_semop |
| loading | sleepable global function file_ioctl() called in non-sleepable prog | 1 | __x64_sys_ioctl |
| loading | sleepable global function ioctl_preallocate() called in non-sleepable prog | 1 | file_ioctl |
| loading | sleepable global function mem_rw() called in non-sleepable prog | 1 | mem_read |
| loading | sleepable global function perf_copy_attr() called in non-sleepable prog | 1 | __x64_sys_perf_event_open |
| loading | sleepable global function wants_mount_setattr() called in non-sleepable prog | 1 | __x64_sys_mount_setattr |
| loading | trusted_ptr_ pointer offset -4294967295 is not allowed | 1 | bpf_list_head_free |
| loading | value -103079215104 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | ext4_ext_rm_idx |
| loading | value -120259084288 makes trusted_ptr_ pointer be out of bounds | 1 | dev_fill_forward_path |
| loading | value -12884901888 makes trusted_ptr_ pointer be out of bounds | 1 | __collect_linked_regs |
| loading | value -137438953472 makes mem pointer be out of bounds | 1 | _pci_assign_resource |
| loading | value -137438953472 makes rdonly_mem pointer be out of bounds | 1 | trace_adjust_address |
| loading | value -154618822656 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | module_get_offset_and_type |
| loading | value -17179869184 makes fp pointer be out of bounds | 1 | zerocopy_fill_skb_from_iter |
| loading | value -2147483648 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | ext4_attr_store |
| loading | value -257698037760 makes trusted_ptr_ pointer be out of bounds | 1 | audit_alloc_name |
| loading | value -3298534883328 makes percpu_ptr_ pointer be out of bounds | 1 | bpf_try_get_buffers |
| loading | value -34359738368 makes mem pointer be out of bounds | 1 | vmemmap_populate_compound_pages |
| loading | value -34359738368 makes ptr_ pointer be out of bounds | 1 | queued_spin_lock_slowpath |
| loading | value -34359738368 makes ptr_or_null_ pointer be out of bounds | 1 | enqueue_task_rt |
| loading | value -34359738368 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | __move_freepages_block |
| loading | value -360777252864 makes percpu_ptr_ pointer be out of bounds | 1 | bpf_event_output |
| loading | value -51539607552 makes mem pointer be out of bounds | 1 | setup_arch_pebs_sample_data |
| loading | value -51539607552 makes ptr_ pointer be out of bounds | 1 | intel_guest_get_msrs |
| loading | value -51539607552 makes ptr_or_null_ pointer be out of bounds | 1 | smp_text_poke_batch_add |
| loading | value -549755813888 makes ptr_ pointer be out of bounds | 1 | bpf_perf_event_output |
| loading | value -68719476736 makes rdonly_mem pointer be out of bounds | 1 | reserve_mem |
| loading | value -8589934592 makes fp pointer be out of bounds | 1 | intel_pmu_lbr_save_brstack |
| loading | value -85899345920 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | mem_cgroup_update_lru_size |
| loading | value 4294967292 makes rdonly_mem pointer be out of bounds | 1 | acpi_ps_get_next_package_length |
| loading | variable percpu_ptr_ access var_off=(0x0; 0x3fffffffc) disallowed | 1 | handle_softirqs |
| loading | variable percpu_ptr_ access var_off=(0x0; 0x7fffffff8) disallowed | 1 | do_try_to_free_pages |
| loading | variable percpu_ptr_or_null_ access var_off=(0x0; 0x1ffffffff) disallowed | 1 | dec_node_page_state |
| loading | variable percpu_ptr_or_null_ access var_off=(0x6; 0x1) disallowed | 1 | inc_node_page_state |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| — | None recorded at this stage | — | — |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

Census evidence (VERIFIED, 2026-11-18): `verified` 20,463 is census 934
(`raw/verified-census-20261117T200619Z`), the 64.6 % point between census 917
(62.4 %) and census 950 (67.4 %), published on the coordinator's 06:36 request
after the six-hour audit. The run's own record is
`experiments/verifier/2026-11-08-raise-verified/census-934-final-20261117.md`.
