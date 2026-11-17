# Kernel measurement

Path: build. Stage: verification.

Scope: Retained normal BPF_PROG_LOAD results; accepted definitions only. Failed/incomplete loads retain unknown execution/native status; no boot or live claim.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-verification-20261116T233811Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31748 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 4065 | 157 | R1 invalid mem access 'scalar' | page_fault_oops; initialize_tlbstate_and_flush; show_state_filter |
| register_initialization | 2682 | 8 | R12 !read_ok | bpf_tail_call_direct_fixup; perf_trace_task_prctl_unknown; copy_files |
| memory_bounds | 1782 | 780 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; rcu_free_wq; process_scheduled_works |
| offset_bounds | 1692 | 501 | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | phys_pud_init; _cpu_up; __do_trace_softirq_raise |
| other | 1252 | 54 | scalar pointer offset -9223372036854775808 is not allowed | phys_p4d_init; kernel_ident_mapping_free; flush_tlb_multi |
| program_context | 303 | 44 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| memory_alignment | 254 | 31 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | free_irq; ring_buffer_reset_online_cpus; bpf_entry_code_get |
| call_structure | 216 | 118 | recursive call from __nla_validate_parse() to __nla_validate_parse() | native_scalar_record_arg; check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id |
| verifier_limit | 123 | 1 | The sequence of 1048577 jumps is too complex. | _parse_integer_limit; cred_fscmp; topo_register_apic |
| ownership | 76 | 2 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 60 | 20 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| stack | 59 | 23 | invalid size of register spill | __arg_track_join; proc_task_name; record_print_text |
| loop_bound | 7 | 7 | infinite loop detected at insn 74 | deferred_probe_timeout_work_func; setup_boot_kprobe_events; seq_buf_do_printk |
| pointer_member_access | 6 | 4 | cannot access ptr member module with moff 0 in struct (anon) with off 0 size 4 | trace_event_dyn_try_get_ref; trace_event_dyn_put_ref; d_add |
| scalar_argument | 3 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |

Recorded entries by tier: trusted 12634 unknown 1534 verified 17579.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | R12 !read_ok | 2489 | __UNIQUE_ID_ati_force_enable_hpet_389; __UNIQUE_ID_sb600_disable_hpet_bar_537; ___perf_sw_event |
| loading | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 613 | __do_trace_alarmtimer_cancel; __do_trace_alarmtimer_fired; __do_trace_alarmtimer_start |
| loading | scalar pointer offset -9223372036854775808 is not allowed | 566 | ___d_drop; __aa_create_ns; __acpi_probe_device_table |
| loading | R1 invalid mem access 'scalar' | 565 | __acpi_pci_root_release_info; __alloc_frozen_pages_noprof; __attach_to_pi_owner |
| loading | R1 invalid mem access 'untrusted_ptr_or_null_' | 389 | ____ip_mc_inc_group; __add_disk; __anon_inode_getfile |
| loading | program of this type cannot use helper bpf_unspec#0 | 325 | ____sys_recvmsg; __arch_hweight32; __arch_hweight64 |
| loading | R2 invalid mem access 'scalar' | 202 | __access_remote_vm; __blk_mq_sched_dispatch_requests; __ext4_unlink |
| loading | same insn cannot be used with different pointers | 169 | __anon_vma_prepare; __blk_flush_plug; __bpf_prog_dev_bound_init |
| loading | program must be sleepable to call sleepable kfunc _copy_from_user | 155 | ____sys_sendmsg; __copy_siginfo_from_user; __get_filter |
| loading | R8 invalid mem access 'scalar' | 133 | __es_insert_extent; __icmp_send; __initstub__kmod_acpi__369_2705_acpi_reserve_motherboard_resources5 |
| loading | The sequence of 1048577 jumps is too complex. | 123 | __absent_pages_in_range; __bpf_prog_select_runtime; __component_add |
| loading | R7 invalid mem access 'scalar' | 122 | __assign_resources_sorted; __ip_do_redirect; __pci_restore_msi_state |
| loading | R6 invalid mem access 'scalar' | 121 | __bpf_prog_get; __dev_forward_skb2; __do_loopback |
| loading | math between percpu_untrusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 114 | __bts_event_start; __cgroup_account_cputime; __get_reqs_available |
| loading | R1 invalid mem access 'trusted_ptr_or_null_' | 113 | __bpf_list_add; __fput; __free_insn_slot |
| loading | math between trusted_ptr_ pointer and register with unbounded min value is not allowed | 113 | IO_APIC_get_PCI_irq_vector; ___free_pages; __free_slab |
| loading | R3 invalid mem access 'scalar' | 111 | __dequeue_entity; __fs_parse; __ftrace_set_clr_event_nolock |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | 111 | __build_id_parse; __copy_skb_header; __ldsem_wake_readers |
| loading | math between untrusted_ptr_ pointer and register with unbounded min value is not allowed | 99 | ___kmalloc_large_node; __aa_label_next_not_in_set; __check_heap_object |
| loading | invalid access to memory, mem_size=1 off=1 size=1 | 93 | __acpi_device_modalias; __add_preferred_console; __device_set_driver_override |
| loading | math between untrusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 92 | __inet_inherit_port; __insert_inode_hash; __intel_shared_reg_get_constraints |
| loading | R1 type=percpu_untrusted_ptr_or_null_ expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_ | 89 | ___neigh_create; __blk_mq_end_request_acct; __dec_node_state |
| loading | invalid access to memory, mem_size=8 off=8 size=8 | 81 | __do_pipe_flags; __memcat_p; __memory_events_show |
| loading | R0 invalid mem access 'scalar' | 79 | __bpf_sk_lookup; __dentry_path; __do_jit |
| loading | R4 invalid mem access 'scalar' | 75 | __acpi_match_device; __bitmap_shift_right; __register_btf_kfunc_id_set |
| loading | math between mem_or_null pointer and register with unbounded min value is not allowed | 74 | ___p4d_free_tlb; ___pmd_free_tlb; ___pud_free_tlb |
| loading | R1 must be referenced or trusted | 73 | __console_rewind_all; __d_lookup_rcu; acpi_fwnode_get_named_child_node |
| loading | R9 invalid mem access 'scalar' | 70 | __detach_mounts; __es_remove_extent; __flush_work |
| loading | R0 !read_ok | 67 | __dentry_kill; __devm_ioremap_resource; __initstub__kmod_virtio__357_726_virtio_init1 |
| loading | R2 invalid mem access 'untrusted_ptr_or_null_' | 66 | __del_gendisk; __generic_remap_file_range_prep; __pci_enable_msix_range |
| loading | invalid func unknown#976 | 63 | __x64_sys_fstat; __x64_sys_fstatfs; __x64_sys_fstatfs64 |
| loading | R5 invalid mem access 'mem_or_null' | 60 | __bpf_xdp_store_bytes; __hmac_sha256_preparekey; aa_dfa_matchn_until |
| loading | R3 !read_ok | 57 | SEQ_printf; __btf_verifier_log; __request_module |
| loading | R3 invalid mem access 'untrusted_ptr_or_null_' | 57 | __blk_mq_get_tag; __ext4_ext_check; __jbd2_journal_refile_buffer |
| loading | recursive call from __nla_validate_parse() to __nla_validate_parse() | 57 | __nla_parse; __nla_validate; __nla_validate_parse |
| loading | invalid access to memory, mem_size=1 off=0 size=8 | 54 | aa_put_buffer; ebpfos_kop_in16_emit_x86; ebpfos_kop_in32_emit_x86 |
| loading | R1 invalid mem access 'mem_or_null' | 53 | __bitmap_clear; __bitmap_set; __file_ref_put |
| loading | math between rdonly_mem pointer and register with unbounded min value is not allowed | 52 | __css_rstat_updated; active_load_balance_cpu_stop; arch_scale_cpu_capacity |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 8 | 51 | __bh_read_batch; __blk_mark_disk_dead; __fget_files_rcu |
| loading | math between mem pointer and register with unbounded min value is not allowed | 49 | __bpf_array_map_seq_show; __hmac_sha256_final; __show_mem |
| loading | R5 invalid mem access 'scalar' | 46 | __early_make_pgtable; __enqueue_entity; __skb_unclone_keeptruesize |
| loading | R12 invalid mem access 'scalar' | 45 | __hw_addr_del_ex; __hw_addr_lookup; __pcie_print_link_status |
| loading | sleepable global function do_getname() called in non-sleepable prog | 42 | __getname_maybe_null; __x64_sys_chdir; __x64_sys_chroot |
| loading | R4 invalid mem access 'mem_or_null' | 41 | __bpf_skb_load_bytes; __lookup_replace; __sha256_update |
| loading | R6 invalid mem access 'mem_or_null' | 38 | __bpf_getsockopt; __ext4_error; __ext4_grp_locked_error |
| loading | R3 invalid mem access 'mem_or_null' | 36 | __aa_find_or_create_ns; __bpf_xdp_load_bytes; __execmem_cache_free |
| loading | R2 32-bit pointer arithmetic prohibited | 35 | __genradix_free; __neigh_fill_info; acpi_bus_generate_netlink_event |
| loading | R1 type=rdonly_percpu_untrusted_mem expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_ | 34 | __break_lease; __fcntl_getlease; __htab_lru_percpu_map_update_elem |
| loading | R2 unbounded memory access, make sure to bounds check any such access | 32 | __register_nmi_handler; __vmap_pages_range_noflush; __xattr_check_inode |
| loading | value -2147483648 makes mem_or_null pointer be out of bounds | 32 | __set_print_fmt; anon_inodefs_dname; blk_mq_hw_sysfs_cpus_show |
| loading | R1 32-bit pointer arithmetic prohibited | 30 | __ip_options_compile; __mt_destroy; __skb_vlan_pop |
| loading | R2 invalid mem access 'mem_or_null' | 30 | __set_task_comm; _get_random_bytes; aa_audit_rule_init |
| loading | R4 !read_ok | 29 | __ext4_msg; _dev_printk; acpi_bios_error |
| loading | R6 invalid mem access 'trusted_ptr_or_null_' | 29 | __free_rcu; __rhashtable_init_noprof; __tcp_sock_set_cork |
| loading | R1 is ptr_device invalid negative access: off=-176 | 28 | block_devnode; block_uevent; cache_type_show |
| loading | R1 type=percpu_ptr_or_null_ expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_ | 28 | __bpf_prog_enter_sleepable; __bpf_prog_enter_sleepable_recur; __do_trace_sys_enter |
| loading | math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not allowed | 28 | ___gnet_stats_copy_basic; __bpf_prog_test_run_raw_tp; __dev_queue_xmit |
| loading | R3 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 27 | addr_to_vb_xa; balance_push; blk_mq_delay_run_hw_queue |
| loading | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 27 | __irq_work_queue_local; account_system_index_time; acpi_processor_osc |
| loading | R1 is ptr_inode invalid negative access: off=-72 | 26 | mem_rw; mountinfo_open; mounts_open |
| loading | R1 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 26 | __x64_sys_memfd_create; __x64_sys_reboot; bpf_iter_attach_task |
| loading | invalid func unknown#1072 | 26 | __bpf_map_area_alloc; __get_user_pages; __kvmalloc_node_noprof |
| loading | R1 is ptr_fc_log invalid variable offset: off=16, var_off=(0x0; 0x38) | 25 | bpf_parse_param; cgroup1_parse_param; cgroup1_reconfigure |
| loading | R2 max value is outside of the allowed memory range | 25 | __p4_pmu_enable_event; __pci_reset_function_locked; __rwmsr_on_cpus |
| loading | math between rdonly_trusted_ptr_ pointer and register with unbounded min value is not allowed | 25 | __pci_set_power_state; audit_match_class; audit_register_class |
| loading | value -2147483648 makes mem pointer be out of bounds | 25 | __d_path; aa_print_debug_params; acpi_dev_resource_interrupt |
| loading | R12 invalid mem access 'mem_or_null' | 23 | address_val; bpf_obj_name_cpy; check_pointer |
| loading | R9 invalid mem access 'untrusted_ptr_or_null_' | 23 | __follow_mount_rcu; __inet_bhash2_update_saddr; bio_seg_gap |
| loading | math between trusted_ptr_ pointer and 7046029254386353131 is not allowed | 23 | __wait_on_freeing_inode; assign_work; bd_abort_claiming |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+52 size 4 | 22 | __iov_iter_get_pages_alloc; __pskb_copy_fclone; __pskb_trim_head |
| loading | R1 type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_ | 21 | __sk_free; alloc_vfsmnt; audit_ns_cb |
| loading | R7 invalid mem access 'untrusted_ptr_or_null_' | 21 | __x64_sys_getcwd; blk_register_queue; ext4_mb_regular_allocator |
| loading | invalid access to memory, mem_size=0 off=0 size=8 | 21 | __fsnotify_parent; __iowrite64_hi_lo; __iowrite64_lo_hi |
| loading | value -2147483648 makes trusted_ptr_ pointer be out of bounds | 21 | __acpi_device_uevent_modalias; __static_call_init; apply_alternatives |
| loading | R2 !read_ok | 20 | __kprobe_event_add_fields; __warn_printk; _printk |
| loading | R6 is ptr_inode invalid negative access: off=-144 | 20 | __ext4_expand_extra_isize; __ext4_new_inode; add_dirent_to_buf |
| loading | R8 invalid mem access 'untrusted_ptr_or_null_' | 20 | __netif_mp_close_rxq; acpi_rs_match_vendor_resource; blk_unregister_queue |
| loading | invalid func unknown#2048 | 20 | __kfifo_to_user; __kfifo_to_user_r; _copy_from_iter |
| loading | math between trusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 20 | __free_one_page; __move_freepages_block; drain_stock |
| loading | value -154618822656 makes rdonly_mem pointer be out of bounds | 20 | __eoi_ioapic_pin; __ioapic_write_entry; alloc_ioapic_saved_registers |
| loading | R0 invalid mem access 'untrusted_ptr_or_null_' | 19 | __tty_insert_flip_string_flags; acpi_ut_mutex_initialize; bio_attempt_front_merge |
| loading | R4 invalid mem access 'untrusted_ptr_or_null_' | 19 | __e820__mapped_all; __ext4_handle_dirty_metadata; __perf_event_set_bpf_prog |
| loading | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | 19 | cpu_show_common; cpu_show_gds; cpu_show_indirect_target_selection |
| loading | R6 invalid mem access 'untrusted_ptr_or_null_' | 19 | acpi_ps_parse_aml; aot_build_elf; arp_filter |
| loading | R8 is ptr_inode invalid negative access: off=-144 | 19 | __ext4_add_entry; __ext4_mark_inode_dirty; check_igot_inode |
| loading | R0 invalid mem access 'rdonly_untrusted_mem_or_null' | 18 | __get_fs_type; __warn; acpi_ns_handle_to_name |
| loading | R1 invalid mem access 'ptr_or_null_' | 18 | __register_binfmt; __sched_clock_work; balance_push_set |
| loading | R3 max value is outside of the allowed memory range | 18 | __sha256_final; acpi_ds_build_internal_object; acpi_ds_create_operand |
| loading | R5 invalid mem access 'untrusted_ptr_or_null_' | 18 | __hw_addr_list_snapshot; acpi_ns_remove_node; bpf_iter_tcp_realloc_batch |
| loading | R8 invalid mem access 'mem_or_null' | 18 | aa_lookupn_profile; copy_remote_vm_str; mangle_path |
| loading | invalid access to memory, mem_size=536 off=-144 size=8 | 18 | ext4_clear_blocks; ext4_clu_mapped; ext4_delete_entry |
| loading | invalid size of register spill | 18 | __x64_sys_fanotify_init; acpi_ut_acquire_mutex; begin_new_exec |
| loading | math between ptr_ pointer and register with unbounded min value is not allowed | 18 | __ftrace_trace_stack; bpf_res_spin_unlock; bpf_res_spin_unlock_irqrestore |
| loading | R1 type=scalar expected=fp | 17 | __import_iovec; __kernfs_iattrs; __x64_sys_pselect6 |
| loading | R3 unbounded memory access, make sure to bounds check any such access | 17 | __acpi_get_override_irq; alarm_expires_remaining; bpf_copy_insn_array_uniq |
| loading | R5 !read_ok | 17 | __btf_verifier_log_type; __ext4_sb_bread_gfp; __ext4_warning |
| loading | arg#0 has unsupported set of tags | 17 | bpf_ebpfos_x86_buffer_fault_load16; bpf_ebpfos_x86_buffer_fault_load16_address_seed; bpf_ebpfos_x86_buffer_fault_load32 |
| loading | invalid access to memory, mem_size=0 off=96 size=8 | 17 | perf_trace_balance_dirty_pages; perf_trace_console; perf_trace_dql_stall_detected |
| loading | R1 unbounded memory access, make sure to bounds check any such access | 16 | alarm_try_to_cancel; alarmtimer_fired; atomic_ptr_type_ok |
| loading | R2 invalid mem access 'ptr_or_null_' | 16 | acpi_os_map_iomem; acpi_tb_set_table_loaded_flag; alloc_pebs_buffer |
| loading | R4 unbounded memory access, make sure to bounds check any such access | 16 | __blk_mq_alloc_requests; crc16; crc32_be |
| loading | R7 is ptr_inode invalid negative access: off=-144 | 16 | __ext4_xattr_set_credits; _ext4_get_block; empty_inline_dir |
| loading | R9 is ptr_list_head invalid negative access: off=-8 | 16 | acpi_nvs_for_each_region; anon_vma_clone; cgroup_transfer_tasks |
| loading | R1 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 15 | adjust_ptr_min_max_vals; check_kfunc_mem_size_reg; check_map_field_pointer |
| loading | invalid access to memory, mem_size=0 off=8 size=8 | 15 | __driver_attach; __sort_r; arch_prepare_bpf_dispatcher |
| loading | math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed | 15 | __sock_gen_cookie; bpf_cpumask_create; bpf_cpumask_release |
| loading | recursive call from btf_field_ranges() to btf_field_ranges() | 15 | btf_field_ranges; check_btf_field_ranges; check_helper_call |
| loading | R4 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 14 | __tracing_resize_ring_buffer; ring_buffer_bytes_cpu; ring_buffer_commit_overrun_cpu |
| loading | R7 is ptr_list_head invalid negative access: off=-16 | 14 | ___slab_alloc; __kmalloc_node_noprof; __kmalloc_node_track_caller_noprof |
| loading | math between trusted_ptr_ pointer and 8224014511697361600 is not allowed | 14 | __sync_dirty_buffer; bh_uptodate_or_lock; end_buffer_async_read_io |
| loading | R1 is ptr_device invalid negative access: off=-8 | 13 | attribute_container_classdev_to_container; dsm_get_label; max_active_show |
| loading | R3 invalid mem access 'trusted_ptr_or_null_' | 13 | __perf_tp_event_target_task; blk_queue_flag_clear; blk_queue_flag_set |
| loading | R7 invalid mem access 'trusted_ptr_or_null_' | 13 | __queue_work; bdi_set_strict_limit; bpf_async_update_prog_callback |
| loading | R9 invalid mem access 'mem_or_null' | 13 | acpi_ex_convert_to_string; acpi_ut_walk_package_tree; ext4_free_data |
| loading | arg#0 expected pointer to stack or const struct bpf_dynptr | 13 | __bpf_dynptr_data; __bpf_dynptr_data_rw; bpf_copy_from_user_dynptr |
| loading | R0 invalid mem access 'mem_or_null' | 12 | aa_label_parse; ebpfos_kop_atomic32_emit_x86; execmem_fill_trapping_insns |
| loading | R1 is ptr_fwnode_handle invalid negative access: off=-8 | 12 | acpi_attr_is_visible; acpi_ged_request_interrupt; acpi_index_show |
| loading | R1 is ptr_list_head invalid negative access: off=-8 | 12 | acpi_power_resource_remove_dependent; bpf_event_notify; cgroup_task_count |
| loading | R2 is ptr_list_head invalid negative access: off=-24 | 12 | __netdev_has_upper_dev; acpi_device_add; add_wait_queue |
| loading | R4 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 12 | add_cpu; cpu_capacity_sysctl_add; cpu_capacity_sysctl_remove |
| loading | invalid access to memory, mem_size=0 off=0 size=1 | 12 | blk_mq_check_expired; bpf_file_fetch_bytes; bpf_selem_alloc |
| loading | invalid access to memory, mem_size=1 off=4 size=1 | 12 | acpi_ut_get_expected_return_types; ebpfos_kop_clflush_emit_x86; ebpfos_kop_current_task_emit_x86 |
| loading | value -51539607552 makes untrusted_ptr_or_null_ pointer be out of bounds | 12 | __next_mem_range; __swiotlb_tbl_unmap_single; acquire_reference_state |
| loading | invalid access to memory, mem_size=1 off=0 size=2 | 11 | ebpfos_kop_load32_emit_x86; ebpfos_kop_pushf64_emit_x86; ebpfos_kop_read_selector_cs_emit_x86 |
| loading | R1 max value is outside of the allowed memory range | 10 | acpi_ds_eval_region_operands; acpi_ds_is_result_used; acpi_ps_create_op |
| loading | R2 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 10 | collapse_large_pages; copy_page_range; do_swap_page |
| loading | R3 is ptr_list_head invalid negative access: off=-24 | 10 | __netdev_adjacent_dev_insert; __netdev_update_lower_level; __netdev_update_upper_level |
| loading | R7 invalid mem access 'mem_or_null' | 10 | __blkdev_issue_zeroout; __ext4_error_inode; __kfifo_out |
| loading | invalid access to memory, mem_size=104 off=104 size=8 | 10 | __aa_transition_rlimits; aa_af_perm; aa_capable |
| loading | invalid access to memory, mem_size=12 off=12 size=4 | 10 | bpf_core_composites_match; bpf_local_storage_map_check_btf; btf_decl_tag_log |
| loading | misaligned access off -1+52 size 4 | 10 | anon_pipe_put_page; generic_pipe_buf_get; generic_pipe_buf_release |
| loading | R1 is ptr_inode invalid negative access: off=-48 | 9 | proc_get_parent_data; proc_misc_d_delete; proc_misc_d_revalidate |
| loading | R12 invalid mem access 'untrusted_ptr_or_null_' | 9 | __sk_mem_reduce_allocated; acpi_hw_get_gpe_block_status; acpi_hw_get_gpe_status |
| loading | R2 invalid mem access 'trusted_ptr_or_null_' | 9 | acpi_ds_obj_stack_pop; bpf_core_parse_spec; fib_route_seq_show |
| loading | R2 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 9 | bpf_ipv4_fib_lookup; fib_check_nh; netdev_get_name |
| loading | R3 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 9 | bpf_explored_state; check_native_callback_arg; check_return_code |
| loading | R3 pointer arithmetic with >>= operator prohibited | 9 | __ipv4_neigh_lookup_noref; __lookup_mnt; arch_prepare_bpf_call |
| loading | R6 is ptr_callback_head invalid negative access: off=-8 | 9 | __dev_map_entry_free; __tlb_remove_table_one_rcu; ext4_destroy_system_zone |
| loading | R8 invalid mem access 'trusted_ptr_or_null_' | 9 | __d_move; cap_convert_nscap; handle_dots |
| loading | invalid access to memory, mem_size=1 off=32 size=8 | 9 | buffer_fault_load16_emit; buffer_fault_load32_emit; buffer_fault_load64_emit |
| loading | invalid read from stack R2 off=0 size=1 | 9 | native_kop_nop_size; netdev_port_same_parent_id; ovl_create_temp |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+4 size 4 | 9 | irq_set_affinity_notifier; kernfs_fop_poll; kernfs_seq_start |
| loading | program must be sleepable to call sleepable kfunc check_zeroed_user | 9 | __x64_sys_file_setattr; __x64_sys_getxattrat; __x64_sys_listns |
| loading | recursive call from native_pointer_word() to native_pointer_word() | 9 | btf_check_subprog_call; btf_native_pointer_word; btf_native_record_entry_contract |
| loading | value -1374389534720 makes ptr_ pointer be out of bounds | 9 | rcu_check_boost_fail; rcu_dump_cpu_stacks; rcu_dump_rcu_node_tree |
| loading | R1 is ptr_list_head invalid negative access: off=-16 | 8 | __netdev_upper_dev_link; ctx_sched_in; ctx_sched_out |
| loading | R2 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 8 | adjust_reg_min_max_vals; check_buffer_size_reg; check_ctx_access |
| loading | R2 pointer \|= pointer prohibited | 8 | __initstub__kmod_init__343_51_pci_arch_init3; __trace_trigger_soft_disabled; kernel_can_power_off |
| loading | R3 32-bit pointer arithmetic prohibited | 8 | arch_prepare_optimized_kprobe; ext4_mb_complex_scan_group; gre_gso_segment |
| loading | R6 is ptr_inode invalid negative access: off=-72 | 8 | ext4_free_in_core_inode; proc_evict_inode; proc_fd_getattr |
| loading | R8 is ptr_list_head invalid negative access: off=-8 | 8 | __tty_hangup; event_triggers_call; klist_next |
| loading | recursive call from replace() to resize() | 8 | fib_insert_alias; fib_remove_alias; fib_table_delete |
| loading | sleepable global function __htab_map_lookup_and_delete_batch() called in non-sleepable prog | 8 | htab_lru_map_lookup_and_delete_batch; htab_lru_map_lookup_batch; htab_lru_percpu_map_lookup_and_delete_batch |
| loading | R0 invalid mem access 'ptr_or_null_' | 7 | __update_idle_core; bts_update; find_lowest_rq |
| loading | R1 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 7 | __dev_get_by_index; bpf_map_offload_map_alloc; dev_get_by_index_rcu |
| loading | R1 is ptr_inode invalid negative access: off=-144 | 7 | ext4_da_write_begin; ext4_da_write_end; ext4_ext_index_trans_blocks |
| loading | R2 is ptr_list_head invalid negative access: off=-8 | 7 | __cgroup_task_count; cgroup_destroy_locked; cgroup_update_frozen |
| loading | R3 invalid mem access 'ptr_or_null_' | 7 | __initstub__kmod_binfmt_elf__485_2142_init_elf_binfmt1; __initstub__kmod_binfmt_script__305_156_init_script_binfmt1; bpf_get_raw_tracepoint |
| loading | R5 invalid mem access 'trusted_ptr_or_null_' | 7 | arch_dup_task_struct; cg_skb_is_valid_access; flow_dissector_is_valid_access |
| loading | R7 32-bit pointer arithmetic prohibited | 7 | __bpf_strtoull; bio_add_vmalloc_chunk; ext4_mb_seq_groups_show |
| loading | invalid access to memory, mem_size=1 off=16 size=8 | 7 | ebpfos_kop_cpuid_emit_x86; movzx16rm8_emit; movzx32rm16_emit |
| loading | invalid access to memory, mem_size=1 off=2 size=1 | 7 | ebpfos_kop_frame_address0_emit_x86; ebpfos_kop_read_cr0_emit_x86; ebpfos_kop_read_cr2_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=6 size=1 | 7 | __trace_find_cmdline; ebpfos_kop_local_add64_emit_x86; ebpfos_kop_local_cmpxchg64_emit_x86 |
| loading | invalid access to memory, mem_size=72 off=72 size=8 | 7 | acpi_data_show; flush_bufs; free_buf |
| loading | invalid access to memory, mem_size=9 off=9 size=1 | 7 | acpi_ev_install_handler; acpi_ev_reg_run; acpi_get_object_info |
| loading | invalid read from stack R1 off=0 size=1 | 7 | devt_from_devname; event_enable_read; nla_put_ifalias |
| loading | misaligned access off (0x0; 0xfffffffffffffffe)+0 size 4 | 7 | __sk_receive_skb; __sock_queue_rcv_skb; dev_loopback_xmit |
| loading | program must be sleepable to call sleepable kfunc strncpy_from_user | 7 | bpf_copy_from_user_str; bpf_raw_tp_link_attach; do_getname |
| loading | value -326417514496 makes untrusted_ptr_or_null_ pointer be out of bounds | 7 | bpf_clear_insn_aux_data; bpf_insn_is_indirect_target; bpf_is_state_visited |
| loading | R1 is ptr_inode invalid negative access: off=-8 | 6 | ovl_cache_entry_new; ovl_dentry_needs_data_copy_up_locked; ovl_dir_modified |
| loading | R1 pointer arithmetic with >>= operator prohibited | 6 | d_alloc_parallel; ip_neigh_gw4; ip_neigh_gw4.33362 |
| loading | R12 invalid mem access 'trusted_ptr_or_null_' | 6 | __dequeue_signal; __ip_make_skb; flock_to_posix_lock |
| loading | R2 is ptr_list_head invalid negative access: off=-32 | 6 | gro_complete; gro_find_complete_by_type; gro_find_receive_by_type |
| loading | R3 is ptr_list_head invalid negative access: off=-32 | 6 | cgroup_attach_task_all; device_links_check_suppliers; gre_gro_complete |
| loading | R6 invalid mem access 'ptr_or_null_' | 6 | dyn_event_release; identify_secondary_cpu; kernel_read_file_from_path_initns |
| loading | R6 is ptr_list_head invalid negative access: off=-8 | 6 | __is_module_percpu_address; module_get_kallsym; netns_bpf_pernet_pre_exit |
| loading | R6 is ptr_sched_dl_entity invalid negative access: off=-412 | 6 | dequeue_dl_entity; enqueue_dl_entity; replenish_dl_entity |
| loading | R9 is ptr_inode invalid negative access: off=-144 | 6 | ext4_bmap; ext4_get_inode_usage; ext4_listxattr |
| loading | invalid access to memory, mem_size=1 off=7 size=4 | 6 | percpu_area_regstore16_emit; percpu_area_regstore64_emit; percpu_area_regstore8_emit |
| loading | invalid access to memory, mem_size=1 off=8 size=8 | 6 | __func_get_name; ntstore32_emit; ntstore64_emit |
| loading | invalid access to memory, mem_size=2 off=2 size=1 | 6 | __static_call_transform; acpi_ex_get_name_string; acpi_ns_lookup |
| loading | invalid access to memory, mem_size=352 off=352 size=8 | 6 | __aa_path_perm; aa_profile_af_perm; aa_profile_ns_perm |
| loading | invalid access to memory, mem_size=4 off=4 size=1 | 6 | btf_pointer_flags; gen_new_estimator; kfunc_pointer_flags |
| loading | invalid access to memory, mem_size=4 off=4 size=4 | 6 | bitmap_to_arr32; devm_platform_get_irqs_affinity_release; ring_buffer_event_length |
| loading | invalid func unknown#440 | 6 | amd_pmu_v2_snapshot_branch_stack; current_save_fsgs; do_softirq |
| loading | math between map_value pointer and register with unbounded min value is not allowed | 6 | acpi_ut_stricmp; insn_get_prefixes; pnp_add_id |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+256 size 4 | 6 | cgroup_init_fs_context; copy_ipcs; proc_apply_options |
| loading | R0 32-bit pointer arithmetic prohibited | 5 | __free_frozen_pages; bpf_fentry_test4; bpf_fentry_test5 |
| loading | R0 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 5 | __check_mem_access; check_map_access_type; maybe_fork_scalars |
| loading | R0 unbounded memory access, make sure to bounds check any such access | 5 | blake2s_final; entity_lag; seq_put_decimal_ull_width |
| loading | R1 invalid mem access 'rdonly_untrusted_mem_or_null' | 5 | aa_path_name; audit_log_d_path; event_trigger_parse_num |
| loading | R1 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 5 | folio_walk_start; mm_find_pmd; page_vma_mapped_walk |
| loading | R1 is ptr_hlist_node invalid negative access: off=-40 | 5 | console_resume_all; console_suspend_all; get_init_console_seq |
| loading | R1 is ptr_list_head invalid negative access: off=-24 | 5 | __locks_wake_up_blocks; __wake_up_common; fwnode_links_purge_suppliers |
| loading | R1 is ptr_list_head invalid negative access: off=-32 | 5 | __device_links_no_driver; __purge_vmap_area_lazy; _vm_unmap_aliases |
| loading | R1 pointer arithmetic with <<= operator prohibited | 5 | __cgroup1_procs_write; bit_waitqueue; cgroup1_procs_write |
| loading | R2 is ptr_inode invalid negative access: off=-144 | 5 | ext4_link; ext4_map_create_blocks; ext4_mb_scan_groups_xa_range |
| loading | R2 is ptr_inode invalid negative access: off=-656 | 5 | balance_dirty_pages_ratelimited_flags; do_writepages; generic_fadvise |
| loading | R2 is ptr_list_head invalid negative access: off=-16 | 5 | netdev_master_upper_dev_get_rcu; put_master_ifindex; tree_contains_unbindable |
| loading | R2 min value is negative, either use unsigned index or do a if (index >=0) check. | 5 | __reserve_bp_slot; apic_update_irq_cfg; inet_bhash2_conflict |
| loading | R3 is ptr_inode invalid negative access: off=-656 | 5 | __folio_start_writeback; file_ra_state_init; filemap_writeback |
| loading | R5 is ptr_btf_id_set8 invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 5 | buffer_context_filter; ebpfos_kprog_component_filter; rdmsr_context_filter |
| loading | R5 unbounded memory access, make sure to bounds check any such access | 5 | ext4_block_bitmap_csum_set; ext4_inode_bitmap_csum_set; ext4_orphan_file_block_trigger |
| loading | R6 is ptr_inode invalid negative access: off=-40 | 5 | ext4_append; ext4_ext_truncate; ext4_ind_truncate |
| loading | R7 unbounded memory access, make sure to bounds check any such access | 5 | alarm_start; early_serial_setup; native_call_arg_reg |
| loading | R8 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 5 | __init_extra_mapping; alloc_new_pud; vmemmap_pgd_populate |
| loading | R8 is ptr_list_head invalid negative access: off=-16 | 5 | audit_add_tree_rule; cleanup_group_ids; kill_rules |
| loading | R9 32-bit pointer arithmetic prohibited | 5 | __udp4_lib_err_encap; icmp_ext_append; ip_check_defrag |
| loading | R9 invalid mem access 'trusted_ptr_or_null_' | 5 | bpf_jit_subprogs; btf_repeat_fields; build_change_hat |
| loading | R9 is ptr_list_head invalid negative access: off=-16 | 5 | __locks_insert_block; ctx_resched; invent_group_ids |
| loading | access beyond struct sock at off 752 size 8 | 5 | __unix_dgram_recvmsg; unix_bpf_recvmsg; unix_read_skb |
| loading | invalid access to memory, mem_size=0 off=-8 size=8 | 5 | bpf_mem_free; bpf_mem_free_rcu; devres_get |
| loading | invalid access to memory, mem_size=0 off=0 size=4 | 5 | copy_map_value; ioread32_rep; iowrite32 |
| loading | invalid access to memory, mem_size=32 off=32 size=8 | 5 | copy_text_view; init_kprobes; property_entry_free_data |
| loading | invalid func unknown#2144 | 5 | __early_set_fixmap; __percpu_ref_switch_mode; __static_call_update_early |
| loading | math between mem_or_null pointer and 7046029254386353131 is not allowed | 5 | __var_waitqueue; alloc_ucounts; get_kprobe |
| loading | math between ptr_or_null_ pointer and register with unbounded min value is not allowed | 5 | __d_lookup_rcu_op_compare; enqueue_task_rt; p4_pmu_enable_event |
| loading | misaligned access off -1+0 size 8 | 5 | __do_fault; block_page_mkwrite; generic_pipe_buf_try_steal |
| loading | value -1683627180032 makes rdonly_mem pointer be out of bounds | 5 | serial8250_get_port; serial8250_resume_port; serial8250_setup_port |
| loading | value -2147483648 makes fp pointer be out of bounds | 5 | acpi_sleep_init; dbg_pnp_show_option; kernel_bind |
| loading | value -2302102470656 makes mem pointer be out of bounds | 5 | bpf_find_containing_subprog; bpf_subprog_returns_two_regs; btf_prepare_func_args |
| loading | value -85899345920 makes rdonly_mem pointer be out of bounds | 5 | __cpuhp_invoke_callback_range; __cpuhp_state_add_instance_cpuslocked; cpuhp_invoke_callback |
| loading | R0 is ptr_pmu invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 4 | __grt_latency_data; arl_h_latency_data; cmt_latency_data |
| loading | R1 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 4 | can_migrate_task; irq_percpu_is_enabled; migration_cpu_stop |
| loading | R1 is ptr_inode invalid negative access: off=-108 | 4 | memfd_check_seals_mmap; memfd_fcntl; memfd_get_seals |
| loading | R1 is ptr_inode invalid negative access: off=-140 | 4 | ext4_convert_inline_data_nolock; ext4_file_write_iter; ext4_truncate |
| loading | R1 is ptr_inode invalid negative access: off=-32 | 4 | ovl_dir_cache; ovl_dir_cache_free; ovl_lowerdata_redirect |
| loading | R1 is ptr_inode invalid negative access: off=-656 | 4 | __folio_mark_dirty; __mark_inode_dirty; bdev_fput |
| loading | R1 pointer += pointer prohibited | 4 | block_invalidate_folio; jbd2_journal_invalidate_folio; journal_end_buffer_io_sync |
| loading | R12 max value is outside of the allowed memory range | 4 | acpi_ps_get_arg; hex_dump_to_buffer; seq_buf_putmem_hex |
| loading | R2 bitwise operator \|= on pointer prohibited | 4 | __mutex_lock; __mutex_lock_interruptible_slowpath; __mutex_lock_killable_slowpath |
| loading | R2 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 4 | cgroup_pidlist_find; find_task_by_vpid; put_pid |
| loading | R2 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 4 | ring_buffer_alloc_read_page; ring_buffer_read_start; ring_buffer_resize |
| loading | R3 is ptr_bpf_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 4 | bpf_cpumask_clear_cpu; bpf_cpumask_set_cpu; bpf_cpumask_test_and_clear_cpu |
| loading | R3 is ptr_inode invalid negative access: off=-48 | 4 | proc_readdir; proc_reg_mmap; proc_reg_poll |
| loading | R3 is ptr_list_head invalid negative access: off=-1 | 4 | __free_pages_ok; copy_folio_from_iter_atomic; copy_page_from_iter |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 4 | ring_buffer_map_get_reader; ring_buffer_read_page; ring_buffer_reset_cpu |
| loading | R4 invalid mem access 'trusted_ptr_or_null_' | 4 | __pci_read_base; bpf_skb_is_valid_access; objpool_init |
| loading | R4 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 4 | bpf_mark_chain_precision; check_stack_read; find_prev_entry |
| loading | R4 is ptr_list_head invalid negative access: off=-16 | 4 | __strn_find_child; alternatives_text_reserved; link_css_set |
| loading | R4 is ptr_list_head invalid negative access: off=-24 | 4 | change_gro_flush_timeout; netdev_has_upper_dev_all_rcu; netdev_sw_irq_coalesce_default_on |
| loading | R5 invalid mem access 'ptr_or_null_' | 4 | intel_pmu_pebs_data_source_adl; intel_pmu_pebs_data_source_arl_h; intel_pmu_pebs_data_source_lnl |
| loading | R6 is ptr_device invalid negative access: off=-968 | 4 | gro_flush_timeout_store; napi_defer_hard_irqs_store; netdev_lock_store |
| loading | R6 is ptr_inode invalid negative access: off=-32 | 4 | proc_sys_make_inode; shmem_get_inode; shmem_mknod |
| loading | R6 is ptr_list_head invalid negative access: off=-24 | 4 | __netdev_adjacent_dev_remove; __netdev_adjacent_dev_unlink_neighbour; acpi_device_del_work_fn |
| loading | R7 invalid mem access 'ptr_or_null_' | 4 | __detach_global_ctx_data; __x64_sys_ioprio_set; syscall_regfunc |
| loading | R7 invalid mem access 'rdonly_mem_or_null' | 4 | iowrite16_rep; iowrite32_rep; iowrite8_rep |
| loading | R7 invalid mem access 'rdonly_untrusted_mem_or_null' | 4 | _kstrtoull; bitmap_parse; kstrtoll |
| loading | R7 is ptr_hlist_node invalid negative access: off=-40 | 4 | __initstub__kmod_printk__563_4465_printk_late_init7; console_force_preferred_locked; printk_kthreads_shutdown |
| loading | R7 is ptr_inode invalid negative access: off=-48 | 4 | proc_getattr; proc_reg_open; proc_root_lookup |
| loading | R7 is ptr_list_head invalid negative access: off=-8 | 4 | kprobe_optimizer_thread; kthreads_update_affinity; shadow_lru_isolate |
| loading | R7 pointer arithmetic with <<= operator prohibited | 4 | folio_copy; out_of_line_wait_on_bit; out_of_line_wait_on_bit_lock |
| loading | R8 is ptr_inode invalid negative access: off=-72 | 4 | call_proc_get_link; pid_getattr; proc_loginuid_write |
| loading | R8 is ptr_list_head invalid negative access: off=-24 | 4 | acpi_dev_found; nh_res_table_upkeep; ovl_cleanup_whiteouts |
| loading | R9 invalid mem access 'ptr_or_null_' | 4 | acpi_tb_copy_dsdt; dyn_events_release_all; memcg_reparent_list_lrus |
| loading | R9 is ptr_list_head invalid negative access: off=-24 | 4 | __dev_change_net_namespace; __netdev_walk_all_upper_dev; netdev_compute_master_upper_features |
| loading | access beyond struct list_head at off 32 size 4 | 4 | flow_indr_dev_register; flow_indr_dev_unregister; mb_cache_destroy |
| loading | arg#1 reference type('UNKNOWN (anon)') candidate matching error: -22 | 4 | audit_net_cb; audit_ptrace_cb; audit_signal_cb |
| loading | invalid access to memory, mem_size=0 off=24 size=8 | 4 | __netdev_nl_sock_priv_init; acpi_ns_walk_namespace; fsnotify_drop_object |
| loading | invalid access to memory, mem_size=1 off=0 size=15 | 4 | __copy_instruction; __recover_optprobed_insn; insn_fetch_from_user_inatomic |
| loading | invalid access to memory, mem_size=1 off=4 size=2 | 4 | ebpfos_kop_clflushopt_emit_x86; ebpfos_kop_cli_save_emit_x86; ebpfos_kop_clwb_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=40 size=8 | 4 | buffer_fault_load16_address_seed_emit; buffer_fault_load32_address_seed_emit; buffer_fault_load64_address_seed_emit |
| loading | invalid access to memory, mem_size=1 off=6 size=4 | 4 | percpu_area_regstore32_emit; percpu_area_xadd32_emit; percpu_regstore32_emit |
| loading | invalid access to memory, mem_size=16 off=16 size=1 | 4 | __ip_options_echo; acpi_ut_verify_cdat_checksum; ext4_xattr_list_entries |
| loading | invalid access to memory, mem_size=16 off=16 size=8 | 4 | acpi_ex_system_memory_space_handler; drop_collected_paths; netlink_policy_dump_loop |
| loading | invalid access to memory, mem_size=24 off=24 size=8 | 4 | __get_xps_queue_idx; bpf_xdp_pull_data; longest_prefix_match |
| loading | invalid access to memory, mem_size=8 off=16 size=4 | 4 | __bpf_get_stackid; alloc_uid; find_user |
| loading | invalid access to memory, mem_size=9216 off=9240 size=4 | 4 | acpi_ioapic_registered; mp_find_ioapic; mp_ioapic_registered |
| loading | math between trusted_ptr_or_null_ pointer and 7046029254386353131 is not allowed | 4 | folio_wait_bit_common; folio_wake_bit; kernfs_drain_open_files |
| loading | math between untrusted_ptr_or_null_ pointer and 17179869180 is not allowed | 4 | xas_create_range; xas_find; xas_find_conflict |
| loading | sleepable global function do_faccessat() called in non-sleepable prog | 4 | __x64_sys_access; __x64_sys_faccessat; __x64_sys_faccessat2 |
| loading | sleepable global function ethtool_rxnfc_copy_struct() called in non-sleepable prog | 4 | ethtool_get_rxfh_fields; ethtool_get_rxnfc; ethtool_set_rxfh_fields |
| loading | sleepable global function path_listxattrat() called in non-sleepable prog | 4 | __x64_sys_flistxattr; __x64_sys_listxattr; __x64_sys_listxattrat |
| loading | sleepable global function path_removexattrat() called in non-sleepable prog | 4 | __x64_sys_fremovexattr; __x64_sys_lremovexattr; __x64_sys_removexattr |
| loading | value -2147483648 makes untrusted_ptr_ pointer be out of bounds | 4 | fixup_exception; native_kop_string_call; native_kop_uaccess_recovery |
| loading | value -51539607552 makes rdonly_mem pointer be out of bounds | 4 | apply_microcode_amd; collect_cpu_info_amd; microcode_bsp_resume |
| loading | R0 is ptr_ext4_ext_path invalid variable offset: off=16, var_off=(0x0; 0x3ffff0) | 3 | ext4_ext_replay_set_iblocks; ext4_ext_replay_update_ex; ext4_ext_shift_extents |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=24, var_off=(0x0; 0x1fffffffe0) | 3 | acpi_ns_load_table; acpi_tb_delete_namespace_by_owner; acpi_tb_get_owner_id |
| loading | R1 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 3 | __ip_dev_find; dev_map_hash_lookup_elem; fib_validate_source |
| loading | R1 is ptr_inode invalid negative access: off=-218 | 3 | __read_extent_tree_block; ext4_ext_calc_credits_for_single_extent; ext4_ext_try_to_merge_right |
| loading | R1 is ptr_inode invalid negative access: off=-40 | 3 | proc_sys_compare; proc_sys_delete; proc_sys_revalidate |
| loading | R1 is ptr_kobject invalid negative access: off=-24 | 3 | netdev_queue_get_ownership; netdev_queue_namespace; netdev_queue_release |
| loading | R1 is ptr_list_head invalid negative access: off=-48 | 3 | alternatives_smp_module_del; audit_tag_tree; audit_trim_trees |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=176, var_off=(0x0; 0xffffffffc0) | 3 | netdev_queue_config; netdev_queue_config_validate; netdev_rx_queue_restart |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=184, var_off=(0x0; 0xffffffffc0) | 3 | netdev_queue_busy; netdev_queue_get_dma_dev; netif_rxq_is_leased |
| loading | R1 is ptr_ucounts invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 3 | dec_rlimit_ucounts; inc_rlimit_get_ucounts; inc_rlimit_ucounts |
| loading | R1 must be a rcu pointer | 3 | bpf_task_work_schedule; bpf_task_work_schedule_resume; bpf_task_work_schedule_signal |
| loading | R1 pointer arithmetic on btf_func prohibited | 3 | backing_file_mmap; load_elf_binary; load_elf_interp |
| loading | R12 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 3 | __migrate_task; cpudl_find; select_task_rq |
| loading | R2 invalid mem access 'rdonly_untrusted_mem_or_null' | 3 | cgroup_max_depth_write; cgroup_max_descendants_write; trace_set_options |
| loading | R2 is not a scalar | 3 | __apply_microcode; __apply_microcode_amd; perf_restore_debug_store |
| loading | R2 is ptr_inode invalid negative access: off=-218 | 3 | ext4_ext_correct_indexes; ext4_ext_insert_extent; ext4_split_extent_at |
| loading | R2 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 3 | page_pool_alloc_netmems; page_pool_release; page_pool_update_nid |
| loading | R2 is ptr_sock_reuseport invalid variable offset: off=48, var_off=(0x0; 0x7fff8) | 3 | reuseport_add_sock; reuseport_resurrect; reuseport_select_sock_by_hash |
| loading | R2 tried to subtract pointer from scalar | 3 | clock_was_set; sched_init_dl_servers; tsc_store_and_check_tsc_adjust |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x23000; 0xff8) | 3 | mlock_folio; mlock_new_folio; munlock_folio |
| loading | R3 is ptr_list_head invalid negative access: off=-16 | 3 | acpi_table_attr_init; event_enable_register_trigger; unix_add_edges |
| loading | R3 is ptr_netdev_queue invalid variable offset: off=16, var_off=(0x0; 0xffffffffc0) | 3 | mq_dump_class; mq_dump_class_stats; mq_leaf |
| loading | R3 is ptr_xa_node invalid variable offset: off=40, var_off=(0x0; 0x7f8) | 3 | __xas_next; __xas_prev; delete_node |
| loading | R4 invalid mem access 'rdonly_untrusted_mem_or_null' | 3 | bpf_d_path; cpu_parse_early_param; parse_set_clear_cpuid |
| loading | R4 is ptr_list_head invalid negative access: off=-8 | 3 | __pause_named_trigger; __pwq_activate_work; change_napi_defer_hard_irqs |
| loading | R5 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 3 | bpf_sk_storage_lookup; cgroup_storage_lookup; task_storage_lookup |
| loading | R5 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 3 | check_map_access; check_resource_leak; process_spin_lock |
| loading | R5 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 3 | softnet_get_online; topology_add_dev; topology_remove_dev |
| loading | R5 is ptr_list_head invalid negative access: off=-1 | 3 | bio_check_pages_dirty; ext4_finish_bio; finish_fault |
| loading | R6 is ptr_callback_head invalid negative access: off=-24 | 3 | auditd_conn_free; blk_mq_free_tags_callback; bpf_async_cb_rcu_tasks_trace_free |
| loading | R6 is ptr_list_head invalid negative access: off=-1 | 3 | __bio_release_pages; iomap_dio_zero; page_cache_pipe_buf_confirm |
| loading | R6 is ptr_list_head invalid negative access: off=-40 | 3 | dev_alloc_name; dev_prep_valid_name; register_netdevice |
| loading | R6 is ptr_mod_tree_node invalid negative access: off=-16 | 3 | __mod_tree_insert; mod_tree_insert; module_section_image_register |
| loading | R6 is ptr_sched_entity invalid negative access: off=-108 | 3 | dequeue_entities; requeue_delayed_entity; update_curr |
| loading | R6 is ptr_tk_fast invalid variable offset: off=8, var_off=(0x0; 0x38) | 3 | ktime_get_mono_fast_ns; ktime_get_raw_fast_ns; ktime_get_real_fast_ns |
| loading | R6 is ptr_work_struct invalid negative access: off=-8 | 3 | acpi_os_execute_deferred; irq_affinity_notify; sock_diag_broadcast_destroy_work |
| loading | R6 unbounded memory access, make sure to bounds check any such access | 3 | __smpboot_create_thread; ntp_adjtimex; param_array_get |
| loading | R7 is ptr_device invalid negative access: off=-144 | 3 | devt_from_partuuid; msi_bus_store; part_uevent |
| loading | R7 is ptr_list_head invalid negative access: off=-56 | 3 | blk_mq_try_issue_list_directly; clockevents_resume; timekeeping_resume |
| loading | R7 is ptr_list_head invalid negative access: off=-88 | 3 | arch_optimize_kprobes; copy_tree; inode_lru_isolate |
| loading | R7 max value is outside of the allowed memory range | 3 | acpi_ut_validate_resource; ident_pud_init; populate_cand_cache |
| loading | R8 invalid mem access 'ptr_or_null_' | 3 | namespace_unlock; sched_cpu_dying; show_state_filter |
| loading | R8 is ptr_inode invalid negative access: off=-656 | 3 | __folio_end_writeback; folio_clear_dirty_for_io; trace_event_raw_event_writeback_write_inode_template |
| loading | R8 unbounded memory access, make sure to bounds check any such access | 3 | copy_strings_kernel; dname_to_vma_addr; map_files_get_link |
| loading | R9 is ptr_list_head invalid negative access: off=-1 | 3 | __free_pages_prepare; free_pages_prepare; unpin_user_page_range_dirty_lock |
| loading | R9 is ptr_list_head invalid negative access: off=-32 | 3 | elevator_find_get; netif_set_threaded; vmalloc_info_show |
| loading | R9 is ptr_list_head invalid negative access: off=-64 | 3 | blk_flush_complete_seq; clocksource_watchdog; lock_mnt_tree |
| loading | R9 max value is outside of the allowed memory range | 3 | kernel_ident_mapping_init; phys_pmd_init; phys_pud_init |
| loading | R9 unbounded memory access, make sure to bounds check any such access | 3 | ioapic_resume; percpu_counter_cpu_dead; unregister_nmi_handler |
| loading | access beyond struct tty_port at off 364 size 4 | 3 | uart_carrier_raised; uart_dtr_rts; uart_free_xmit_buf |
| loading | arg#0 expected pointer to map value or allocated object | 3 | bpf_list_push_back_impl; bpf_list_push_front_impl; bpf_rbtree_add_impl |
| loading | arg#0 pointer type STRUCT xregs_state must point to scalar, or struct with scalar | 3 | intel_pmu_arch_lbr_read_xsave; intel_pmu_arch_lbr_xrstors; intel_pmu_arch_lbr_xsaves |
| loading | cannot return stack pointer to the caller | 3 | range_string; resource_or_range; resource_string |
| loading | cannot spill pointers to stack into stack frame of the caller | 3 | bio_await; blk_execute_rq; submit_bio_wait |
| loading | dereference of modified mem_or_null ptr R1 off=1 disallowed | 3 | bpf_strchrnul; bpf_strnlen; bpf_strrchr |
| loading | invalid access to memory, mem_size=0 off=0 size=2 | 3 | ioread16_rep; iowrite16; iowrite16be |
| loading | invalid access to memory, mem_size=0 off=0 size=536870911 | 3 | _copy_from_user; copy_from_user_nofault; text_poke_memcpy |
| loading | invalid access to memory, mem_size=3 off=3 size=1 | 3 | ip4_addr_string_sa; ip6_addr_string_sa; rtc_str |
| loading | invalid access to memory, mem_size=520 off=520 size=8 | 3 | bpf_mprog_pos_after; bpf_mprog_pos_before; bpf_mprog_pos_exact |
| loading | invalid access to memory, mem_size=552 off=552 size=4 | 3 | _ext4_show_options; ext4_seq_options_show; ext4_show_options |
| loading | invalid access to memory, mem_size=6 off=6 size=1 | 3 | dev_vprintk_emit; l1tf_cmdline; oops_setup |
| loading | invalid access to memory, mem_size=64 off=64 size=8 | 3 | __rht_bucket_nested; nested_bucket_table_free; rht_bucket_nested_insert |
| loading | invalid access to memory, mem_size=8 off=152 size=8 | 3 | rtnl_ensure_unique_netns; rtnl_link_get_net_capable; rtnl_link_get_net_ifla |
| loading | invalid access to memory, mem_size=8 off=16 size=8 | 3 | nh_check_attr_group; nh_grp_hw_stats_report_delta; param_array_free |
| loading | invalid access to memory, mem_size=8 off=24 size=8 | 3 | free_pids; rtnl_dev_get; verify_table_headers |
| loading | invalid access to memory, mem_size=8 off=8 size=1 | 3 | acpi_cmos_rtc_space_handler; acpi_ex_field_datum_io; acpi_parse_x2apic_nmi |
| loading | invalid access to memory, mem_size=8 off=8 size=4 | 3 | acpi_parse_ioapic; acpi_parse_sapic; groups_search |
| loading | invalid access to memory, mem_size=80 off=80 size=8 | 3 | bpf_netns_link_fill_info; tcx_link_fdinfo; tcx_link_fill_info |
| loading | invalid access to memory, mem_size=9216 off=9216 size=4 | 3 | clear_IO_APIC; enable_IO_APIC; setup_IO_APIC_irqs |
| loading | invalid access to memory, mem_size=9216 off=9224 size=8 | 3 | mask_ioapic_entries; restore_ioapic_entries; save_ioapic_entries |
| loading | invalid func unknown#2208 | 3 | __x64_sys_gettimeofday; raw_getsockopt; udp_lib_getsockopt |
| loading | invalid func unknown#880 | 3 | exc_int3; irqentry_exit; x86_gsbase_read_cpu_inactive |
| loading | invalid unbounded variable-offset write to stack R2 | 3 | dev_map_enqueue_multi; dev_map_redirect_multi; ovl_get_nlink |
| loading | math between untrusted_ptr_ pointer and 7046029254386353131 is not allowed | 3 | bpf_selem_link_map; ext4_evict_ea_inode; super_lock |
| loading | math between untrusted_ptr_ pointer and 8224014511697361600 is not allowed | 3 | __bread_gfp; __breadahead; jbd2_journal_get_descriptor_buffer |
| loading | math between untrusted_ptr_or_null_ pointer and 7046029254386353131 is not allowed | 3 | bd_prepare_to_claim; bpf_selem_unlink_nofail; fsnotify_sb_delete |
| loading | mem_or_null pointer offset -9223372036854775808 is not allowed | 3 | get_kthread_comm; seccomp_actions_logged_handler; seccomp_names_from_actions_logged |
| loading | misaligned access off (0x0; 0xfffffffffffffffc)+0 size 8 | 3 | __x64_sys_getdents; __x64_sys_getdents64; __x64_sys_old_readdir |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+192 size 4 | 3 | seq_release_net; single_release_net; vfs_dup_fs_context |
| loading | program must be sleepable to call sleepable kfunc css_rstat_flush | 3 | __mem_cgroup_flush_stats; cgroup_base_stat_cputime_show; css_rstat_exit |
| loading | recursive call from __btf_scalar_region() to __btf_scalar_region() | 3 | __btf_scalar_region; btf_core_scalar_global; btf_type_is_scalar_region |
| loading | recursive call from __skb_datagram_iter() to __skb_datagram_iter() | 3 | __skb_datagram_iter; skb_copy_and_csum_datagram_msg; skb_copy_datagram_iter |
| loading | recursive call from free_ext_idx() to free_ext_idx() | 3 | ext4_ext_migrate; free_ext_block; free_ext_idx |
| loading | sleepable global function do_fchmodat() called in non-sleepable prog | 3 | __x64_sys_chmod; __x64_sys_fchmodat; __x64_sys_fchmodat2 |
| loading | sleepable global function path_getxattrat() called in non-sleepable prog | 3 | __x64_sys_fgetxattr; __x64_sys_getxattr; __x64_sys_lgetxattr |
| loading | sleepable global function path_setxattrat() called in non-sleepable prog | 3 | __x64_sys_fsetxattr; __x64_sys_lsetxattr; __x64_sys_setxattr |
| loading | value -2147483648 makes untrusted_ptr_or_null_ pointer be out of bounds | 3 | complete_formation; ignore_event; print_array |
| loading | value -2302102470656 makes trusted_ptr_ pointer be out of bounds | 3 | bpf_check_cfg; call_instance; init_func_state |
| loading | R0 bitwise operator \|= on pointer prohibited | 2 | bpf_sk_redirect_hash; downgrade_write |
| loading | R0 invalid mem access 'trusted_ptr_or_null_' | 2 | cgroup_finalize_control; cgroup_lock_and_drain_offline |
| loading | R0 is ptr_device invalid negative access: off=-176 | 2 | blk_lookup_devt; disk_seqf_start |
| loading | R0 is ptr_list_head invalid negative access: off=-8 | 2 | __sk_msg_recvmsg; find_module_all |
| loading | R0 pointer arithmetic with >>= operator prohibited | 2 | __netlink_lookup; sx_hashfn |
| loading | R1 bitwise operator &= on pointer prohibited | 2 | blk_rq_map_kern; pbus_select_window_for_type |
| loading | R1 bitwise operator \|= on pointer prohibited | 2 | dma_alloc_noncontiguous; mt_free_walk |
| loading | R1 invalid mem access 'btf_func' | 2 | tcp_sacktag_skip; tcp_undo_cwnd_reduction |
| loading | R1 is ptr_bpf_cpu_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 2 | __cpu_map_entry_replace; cpu_map_delete_elem |
| loading | R1 is ptr_bpf_insn_aux_data invalid variable offset: off=88, var_off=(0x0; 0xfffffffff8) | 2 | bpf_compute_scc; bpf_insn_successors |
| loading | R1 is ptr_cacheinfo invalid variable offset: off=4, var_off=(0x0; 0x7ffffffff8) | 2 | cpu_map_shared_cache; update_per_cpu_data_slice_size |
| loading | R1 is ptr_cacheinfo invalid variable offset: off=40, var_off=(0x0; 0x7ffffffff8) | 2 | last_level_cache_is_shared; last_level_cache_is_valid |
| loading | R1 is ptr_device invalid negative access: off=-144 | 2 | part_partition_show; part_ro_show |
| loading | R1 is ptr_device invalid negative access: off=-24 | 2 | match_dev_by_label; match_dev_by_uuid |
| loading | R1 is ptr_device invalid negative access: off=-48 | 2 | fw_devlink_dev_sync_state; fw_devlink_no_driver |
| loading | R1 is ptr_device invalid negative access: off=-968 | 2 | net_get_ownership; net_namespace |
| loading | R1 is ptr_fsnotify_mark invalid negative access: off=-16 | 2 | audit_watch_free_mark; audit_watch_handle_event |
| loading | R1 is ptr_hlist_node invalid negative access: off=-80 | 2 | page_pool_check_memory_provider; show_cons_active |
| loading | R1 is ptr_inode invalid negative access: off=-142 | 2 | ext4_fill_raw_inode; ext4_symlink |
| loading | R1 is ptr_list_head invalid negative access: off=-1 | 2 | __iomap_read_end_io; mpage_write_end_io |
| loading | R1 is ptr_list_head invalid negative access: off=-15 | 2 | __kmem_cache_shrink; __kmem_cache_shutdown |
| loading | R1 is ptr_list_head invalid negative access: off=-40 | 2 | register_trigger; show_one_workqueue |
| loading | R1 is ptr_netlink_table invalid variable offset: off=160, var_off=(0x0; 0xfffff8) | 2 | netlink_broadcast_filtered; netlink_set_err |
| loading | R1 is ptr_ns_common invalid negative access: off=-64 | 2 | pidns_owner; userns_owner |
| loading | R1 is ptr_pglist_data invalid variable offset: off=96, var_off=(0x0; 0xfc0) | 2 | dec_zone_page_state; inc_zone_page_state |
| loading | R1 is ptr_rb_node invalid negative access: off=-16 | 2 | free_vmap_area_rb_augment_cb_propagate; free_vmap_area_rb_augment_cb_rotate |
| loading | R1 is ptr_rb_node invalid negative access: off=-32 | 2 | __anon_vma_interval_tree_augment_rotate; anon_vma_interval_tree_iter_first |
| loading | R1 is ptr_wait_queue_entry invalid negative access: off=-8 | 2 | ep_poll_callback; pollwake |
| loading | R1 must be a known constant | 2 | bpf_obj_new_impl; bpf_percpu_obj_new_impl |
| loading | R12 is ptr_inode invalid negative access: off=-144 | 2 | __ext4_find_entry; ext4_fileattr_set |
| loading | R12 is ptr_list_head invalid negative access: off=-1 | 2 | __read_end_io; mpage_read_end_io |
| loading | R12 is ptr_list_head invalid negative access: off=-24 | 2 | decay_va_pool_node; plist_add |
| loading | R12 is ptr_ubuf_info invalid negative access: off=-16 | 2 | msg_zerocopy_put_abort; tcp_sendmsg_locked |
| loading | R2 is ptr_address_space invalid negative access: off=-1 | 2 | folio_lock_anon_vma_read; rmap_walk_anon |
| loading | R2 is ptr_device_driver invalid negative access: off=-32 | 2 | auxiliary_bus_shutdown; platform_remove |
| loading | R2 is ptr_device_driver invalid negative access: off=-40 | 2 | acpi_bus_match; auxiliary_bus_remove |
| loading | R2 is ptr_ext4_ext_path invalid variable offset: off=16, var_off=(0x0; 0x3ffff0) | 2 | ext4_ext_find_goal; ext4_ext_replay_shrink_inode |
| loading | R2 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | dev_add_physical_location; ged_probe |
| loading | R2 is ptr_htab_elem invalid variable offset: off=48, var_off=(0x0; 0xfffffff8) | 2 | check_and_cancel_fields; free_htab_elem |
| loading | R2 is ptr_inode invalid negative access: off=-32 | 2 | ovl_cache_put; ovl_dir_release |
| loading | R2 is ptr_inode invalid negative access: off=-52 | 2 | __track_inode; __track_range |
| loading | R2 is ptr_list_head invalid negative access: off=-40 | 2 | cgroup_task_free; flow_indr_dev_setup_offload |
| loading | R2 is ptr_nlattr invalid variable offset: off=-1, var_off=(0x0; 0xffff) | 2 | fib_metrics_match; ip_fib_metrics_init |
| loading | R2 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 2 | __free_pages_core; free_reserved_page |
| loading | R2 is ptr_sock invalid negative access: off=-56 | 2 | udp_get_next; udp_seq_next |
| loading | R2 is ptr_vfsmount invalid negative access: off=-16 | 2 | do_lock_mount; prepend_path |
| loading | R3 invalid mem access 'btf_func' | 2 | tcp_try_keep_open; tcp_try_to_open |
| loading | R3 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 2 | bpf_add_kfunc_desc; check_subprogs |
| loading | R3 is ptr_dma_block invalid variable offset: off=0, var_off=(0x0; 0xfffffff8) | 2 | dma_pool_alloc; dma_pool_free |
| loading | R3 is ptr_hlist_node invalid negative access: off=-24 | 2 | ping_get_next; raw_get_next |
| loading | R3 is ptr_list_head invalid negative access: off=-56 | 2 | replace_chunk; sched_rq_cmp |
| loading | R3 is ptr_netlink_table invalid variable offset: off=168, var_off=(0x0; 0xfffff8) | 2 | netlink_update_listeners; netlink_update_socket_mc |
| loading | R3 is ptr_scatterlist invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 2 | __sg_alloc_table; __sg_free_table |
| loading | R3 is ptr_xa_node invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 2 | xas_clear_mark; xas_set_mark |
| loading | R3 min value is negative, either use unsigned or 'var &= const' | 2 | btf_show_start_type; ebpfos_ptview_read_native |
| loading | R3 pointer \|= pointer prohibited | 2 | __perf_event_task_sched_out; print_unknown_bootoptions |
| loading | R4 32-bit pointer arithmetic prohibited | 2 | ext4_mb_scan_aligned; mas_wr_walk_descend |
| loading | R4 bitwise operator \|= on pointer prohibited | 2 | __tlb_remove_folio_pages; __tlb_remove_folio_pages_size |
| loading | R4 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 2 | __vunmap_range_noflush; free_pgd_range |
| loading | R4 is ptr_bpf_func_info invalid variable offset: off=4, var_off=(0x0; 0x7fffffff8) | 2 | bpf_prog_kallsyms_add; btf_func_null_args |
| loading | R4 is ptr_inode invalid negative access: off=-48 | 2 | proc_reg_llseek; proc_reg_unlocked_ioctl |
| loading | R4 is ptr_list_head invalid negative access: off=-32 | 2 | eth_gro_complete; redirty_tail_locked |
| loading | R4 is ptr_x86_topology_system invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 2 | topology_get_logical_id; topology_unit_count |
| loading | R4 max value is outside of the allowed memory range | 2 | acpi_rs_get_resource_source; audit_log_n_hex |
| loading | R4 pointer arithmetic with >>= operator prohibited | 2 | arp_hash; make_visible |
| loading | R5 bitwise operator &= on pointer prohibited | 2 | arch_invalidate_pmem; clflush_cache_range |
| loading | R5 bitwise operator \|= on pointer prohibited | 2 | insert_work; rwsem_mark_wake |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 2 | bpf_fetch_kfunc_arg_meta; bpf_get_kfunc_addr |
| loading | R5 is ptr_inode invalid negative access: off=-48 | 2 | proc_reg_read; proc_reg_write |
| loading | R5 is ptr_rb_node invalid negative access: off=-16 | 2 | insert_vmap_area_augment; vmap_init_free_space |
| loading | R5 max value is outside of the allowed memory range | 2 | acpi_install_method; ident_pmd_init |
| loading | R6 !read_ok | 2 | futex_requeue; futex_wake_op |
| loading | R6 invalid mem access 'btf_func' | 2 | tcp_rcv_fastopen_synack; tcp_sacktag_walk |
| loading | R6 is ptr_bpf_map invalid variable offset: off=336, var_off=(0x0; 0x7fffffff8) | 2 | bpf_fd_reuseport_array_update_elem; reuseport_array_delete_elem |
| loading | R6 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 2 | btf_struct_ids_match; btf_struct_walk |
| loading | R6 is ptr_callback_head invalid negative access: off=-16 | 2 | __bpf_event_entry_free; rcu_free_slab |
| loading | R6 is ptr_callback_head invalid negative access: off=-32 | 2 | neigh_hash_free_rcu; rcu_free_pool |
| loading | R6 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 2 | __queue_delayed_work; rt_cpu_seq_next |
| loading | R6 is ptr_device invalid negative access: off=-8 | 2 | attribute_container_add_attrs; attribute_container_remove_attrs |
| loading | R6 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | pnpacpi_disable_resources; pnpacpi_set_resources |
| loading | R6 is ptr_inode invalid negative access: off=-218 | 2 | ext4_ext_try_to_merge; ext4_split_convert_extents |
| loading | R6 is ptr_inode invalid negative access: off=-48 | 2 | proc_get_inode; proc_setattr |
| loading | R6 is ptr_list_head invalid negative access: off=-136 | 2 | flush_workqueue_prep_pwqs; tty_lookup_driver |
| loading | R6 is ptr_list_head invalid negative access: off=-16 | 2 | __aa_lookupn_ns; fsnotify_unmount_inodes |
| loading | R6 is ptr_netdev_queue invalid variable offset: off=144, var_off=(0x0; 0xffffc0) | 2 | __qdisc_run; __skb_dequeue_bad_txq |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-24 | 2 | var_wake_function; wake_bit_function |
| loading | R6 is ptr_work_struct invalid negative access: off=-16 | 2 | blk_mq_requeue_work; ext4_end_io_rsv_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-24 | 2 | acpi_os_map_remove; async_run_entry_fn |
| loading | R6 max value is outside of the allowed memory range | 2 | ext4_insert_dentry; irq_affinity_setup |
| loading | R6 pointer += pointer prohibited | 2 | pfn_range_intersects_zones; pgdat_balanced |
| loading | R7 invalid mem access 'btf_func' | 2 | tcp_ld_RTO_revert; tcp_newreno_mark_lost |
| loading | R7 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 2 | __cpa_process_fault; populate_extra_pmd |
| loading | R7 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 2 | __check_reg_arg; clear_caller_saved_regs |
| loading | R7 is ptr_inode invalid negative access: off=-160 | 2 | ext4_xattr_block_find; ext4_xattr_get_block |
| loading | R7 is ptr_inode invalid negative access: off=-40 | 2 | ext4_dio_write_end_io; proc_sys_open |
| loading | R7 is ptr_inode invalid negative access: off=-56 | 2 | ext4_fc_track_template; proc_map_files_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-64 | 2 | proc_fd_instantiate; proc_fdinfo_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-656 | 2 | trace_event_raw_event_writeback_sb_inodes_requeue; writeback_single_inode |
| loading | R7 is ptr_inode invalid negative access: off=-72 | 2 | proc_fdinfo_permission; proc_tid_comm_permission |
| loading | R7 is ptr_list_head invalid negative access: off=-24 | 2 | audit_update_watch; kernfs_notify_workfn |
| loading | R7 is ptr_list_head invalid negative access: off=-96 | 2 | perf_event_task_disable; perf_event_task_enable |
| loading | R7 is ptr_work_struct invalid negative access: off=-8 | 2 | cgroup_pidlist_destroy_work_fn; sync_rcu_do_polled_gp |
| loading | R8 32-bit pointer arithmetic prohibited | 2 | __skb_flow_dissect; skb_checksum_trimmed |
| loading | R8 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 2 | __set_cpus_allowed_ptr_locked; migrate_to_reboot_cpu |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-16 | 2 | software_node_notify; software_node_notify_remove |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | acpi_dma_get_range; acpi_pci_bridge_d3 |
| loading | R8 is ptr_hlist_node invalid negative access: off=-8 | 2 | propagate_mount_busy; propagate_mount_unlock |
| loading | R8 is ptr_inode invalid negative access: off=-40 | 2 | proc_sys_lookup; proc_sys_permission |
| loading | R8 is ptr_list_head invalid negative access: off=-136 | 2 | drain_workqueue; shrink_dentry_list |
| loading | R8 is ptr_list_head invalid negative access: off=-32 | 2 | move_expired_inodes; unbind_device_store |
| loading | R8 is ptr_list_head invalid negative access: off=-768 | 2 | blk_mq_alloc_sched_res_batch; blk_mq_free_sched_res_batch |
| loading | R8 is ptr_work_struct invalid negative access: off=-64 | 2 | bpf_map_free_deferred; vmpressure_work_fn |
| loading | R8 min value is negative, either use unsigned index or do a if (index >=0) check. | 2 | bitmap_cut; univ8250_console_setup |
| loading | R8 pointer arithmetic with >>= operator prohibited | 2 | __d_lookup_unhash; get_mountpoint |
| loading | R9 is ptr_hlist_node invalid negative access: off=-8 | 2 | eventpoll_release_file; fsnotify_set_children_dentry_flags |
| loading | R9 is ptr_hlist_nulls_node invalid negative access: off=-24 | 2 | __inet_lookup_listener; inet_lhash2_lookup |
| loading | R9 is ptr_inode invalid negative access: off=-40 | 2 | proc_sys_getattr; proc_sys_poll |
| loading | R9 is ptr_inode invalid negative access: off=-72 | 2 | map_files_d_revalidate; proc_task_getattr |
| loading | R9 is ptr_list_head invalid negative access: off=-104 | 2 | drop_pagecache_sb; evict_inodes |
| loading | R9 is ptr_list_head invalid negative access: off=-112 | 2 | cgroup_attach_task; cgroup_migrate |
| loading | R9 is ptr_list_head invalid negative access: off=-136 | 2 | destroy_workqueue; wq_adjust_max_active |
| loading | R9 is ptr_list_head invalid negative access: off=-176 | 2 | __writeback_inodes_wb; writeback_sb_inodes |
| loading | R9 is ptr_list_head invalid negative access: off=-288 | 2 | find_lock_task_mm; try_to_set_owner |
| loading | R9 is ptr_list_head invalid negative access: off=-56 | 2 | deliver_ptype_list_skb; seccomp_notify_detach |
| loading | R9 is ptr_work_struct invalid negative access: off=-224 | 2 | ext4_discard_work; wb_update_bandwidth_workfn |
| loading | access beyond struct bpf_map at off 416 size 4 | 2 | sock_hash_delete_elem; sock_map_remove_links |
| loading | access beyond struct fwnode_handle at off 1096 size 8 | 2 | acpi_bind_one; acpi_unbind_one |
| loading | access beyond struct inode at off 552 size 8 | 2 | ovl_llseek; ovl_nlink_start |
| loading | access beyond struct kobject at off 64 size 8 | 2 | elv_attr_show; elv_attr_store |
| loading | access beyond struct page at off 112 size 4 | 2 | folio_add_file_rmap_ptes; folio_remove_rmap_ptes |
| loading | access beyond struct sock at off 944 size 8 | 2 | __netlink_dump_start; netlink_dump |
| loading | arg#0 has pointer tag, but is not a pointer type | 2 | release_pages; rtc_tm_to_ktime |
| loading | arg#0 pointer type STRUCT fpstate must point to scalar, or struct with scalar | 2 | fpregs_lock_and_load; switch_fpu_return |
| loading | arg#0 reference type('STRUCT console') is ambiguous | 2 | nbcon_kthread_func; try_enable_preferred_console |
| loading | arg#1 has pointer tag, but is not a pointer type | 2 | ethtool_check_max_channel; zero_fill_bio_iter |
| loading | arg#1 pointer type STRUCT msi_msg must point to scalar, or struct with scalar | 2 | ioapic_configure_entry; msi_domain_set_affinity |
| loading | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | 2 | __d_add; d_add |
| loading | cannot access ptr member module with moff 0 in struct (anon) with off 0 size 4 | 2 | trace_event_dyn_put_ref; trace_event_dyn_try_get_ref |
| loading | invalid access to memory, mem_size=0 off=40 size=4 | 2 | task_seq_next; task_seq_stop |
| loading | invalid access to memory, mem_size=1 off=0 size=4 | 2 | ebpfos_kop_rdfsbase32_emit_x86; ebpfos_kop_return_address0_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=11 size=4 | 2 | percpu_area_store16_emit; percpu_store16_emit |
| loading | invalid access to memory, mem_size=1 off=12 size=4 | 2 | percpu_area_store32_emit; percpu_store32_emit |
| loading | invalid access to memory, mem_size=1 off=15 size=4 | 2 | percpu_area_store64_emit; percpu_store64_emit |
| loading | invalid access to memory, mem_size=1 off=3 size=4 | 2 | ebpfos_kop_percpu_area_read32_emit_x86; ebpfos_kop_percpu_read32_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=9 size=4 | 2 | percpu_area_store8_emit; percpu_store8_emit |
| loading | invalid access to memory, mem_size=10 off=10 size=2 | 2 | arg_track_eq; verbose_arg_track |
| loading | invalid access to memory, mem_size=12 off=16 size=4 | 2 | btf_enum_show; btf_func_proto_log |
| loading | invalid access to memory, mem_size=128 off=136 size=4 | 2 | fib_info_hash_bucket; sock_init_data_uid |
| loading | invalid access to memory, mem_size=136 off=152 size=1 | 2 | ipv4_confirm_neigh; ipv4_neigh_lookup |
| loading | invalid access to memory, mem_size=16 off=16 size=4 | 2 | __sock_cmsg_send; rb_validate_buffer |
| loading | invalid access to memory, mem_size=20 off=20 size=4 | 2 | tcp_gro_receive; tcp_validate_incoming |
| loading | invalid access to memory, mem_size=2096 off=2096 size=8 | 2 | pfn_range_is_mapped; reserve_initrd |
| loading | invalid access to memory, mem_size=256 off=264 size=1 | 2 | kprobe_trace_func; kretprobe_trace_func |
| loading | invalid access to memory, mem_size=2624 off=2640 size=4 | 2 | __e820__range_update; _e820__mapped_any |
| loading | invalid access to memory, mem_size=336 off=336 size=8 | 2 | reuseport_array_lookup_elem; ringbuf_map_mem_usage |
| loading | invalid access to memory, mem_size=40 off=40 size=8 | 2 | iov_iter_alignment_iovec; iov_npages |
| loading | invalid access to memory, mem_size=48 off=48 size=8 | 2 | __reuseport_detach_sock; reuseport_detach_sock |
| loading | invalid access to memory, mem_size=536 off=-104 size=8 | 2 | shmem_inode_acct_blocks; shmem_inode_unacct_blocks |
| loading | invalid access to memory, mem_size=536 off=-32 size=8 | 2 | __ext4_ext_dirty; ext4_swap_extents |
| loading | invalid access to memory, mem_size=536 off=-72 size=8 | 2 | proc_fd_permission; proc_pid_permission |
| loading | invalid access to memory, mem_size=536 off=698 size=2 | 2 | ext4_read_inline_link; ext4_write_inline_data |
| loading | invalid access to memory, mem_size=536 off=856 size=8 | 2 | ext4_xattr_block_csum; ext4_xattr_block_csum_set |
| loading | invalid access to memory, mem_size=64 off=216 size=8 | 2 | virtqueue_map_page_attrs; virtqueue_unmap_page_attrs |
| loading | invalid access to memory, mem_size=64 off=72 size=8 | 2 | pcpu_setup_first_chunk; setup_pebs_adaptive_sample_data |
| loading | invalid access to memory, mem_size=7 off=7 size=1 | 2 | pnpacpi_parse_irq_option; process_sysctl_arg |
| loading | invalid access to memory, mem_size=728 off=1512 size=4 | 2 | sock_set_timestamping; tcp_stream_memory_free |
| loading | invalid access to memory, mem_size=728 off=1600 size=4 | 2 | tcp_data_ready; tcp_send_ack |
| loading | invalid access to memory, mem_size=728 off=728 size=8 | 2 | netlink_has_listeners; sk_psock_verdict_data_ready |
| loading | invalid access to memory, mem_size=8 off=120 size=8 | 2 | ip_tunnel_netlink_encap_parms; ndo_dflt_fdb_add |
| loading | invalid access to memory, mem_size=80 off=96 size=8 | 2 | audit_tree_match; bpf_tracing_link_fill_link_info |
| loading | invalid access to memory, mem_size=96 off=96 size=1 | 2 | bpf_prog_kop_requirements; ebpfos_kop_native_argument6_emit_x86 |
| loading | invalid func unknown#1592 | 2 | ethtool_get_features; handle_futex_death |
| loading | invalid func unknown#2216 | 2 | ethtool_get_settings; ptrace_readdata |
| loading | invalid func unknown#3120 | 2 | bpf_copy_to_user; bpf_iter_link_fill_link_info |
| loading | invalid func unknown#456 | 2 | alloc_bulk; bpf_mem_alloc_init |
| loading | invalid read from stack off -30+0 size 2 | 2 | __arg_track_join; arg_merge_offsets |
| loading | invalid unbounded variable-offset write to stack R4 | 2 | cpu_map_kthread_run; insn_array_update_elem |
| loading | kernel function save_fpregs_to_fpstate args#0 expected pointer to STRUCT fpu but R1 has a pointer to STRUCT task_struct | 2 | __switch_to; kernel_fpu_begin_mask |
| loading | math between fp pointer and register with unbounded min value is not allowed | 2 | intel_pmu_lbr_save_brstack; zlib_inflate_table |
| loading | math between percpu_mem pointer and register with unbounded min value is not allowed | 2 | fib_nh_common_init; rt_fibinfo_free_cpus |
| loading | math between percpu_mem_or_null pointer and register with unbounded min value is not allowed | 2 | snmp_fold_field; unregister_wide_hw_breakpoint |
| loading | math between ptr_or_null_ pointer and 7046029254386353131 is not allowed | 2 | __initstub__kmod_ucount__191_362_user_namespace_sysctl_init4; user_namespace_sysctl_init |
| loading | math between trusted_ptr_or_null_ pointer and 8224014511697361600 is not allowed | 2 | ext4_xattr_release_block; jbd2_journal_release_jbd_inode |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+104 size 8 | 2 | mm_drop_all_locks; mm_take_all_locks |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+120 size 4 | 2 | perf_ioctl; perf_read |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+56 size 8 | 2 | kernfs_fop_read_iter; kernfs_fop_write_iter |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+88 size 4 | 2 | bpf_timer_cancel_async; bpf_wq_start |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+96 size 4 | 2 | bpf_iter_udp_batch; jbd2_fc_wait_bufs |
| loading | misaligned access off 51+0 size 4 | 2 | bio_iov_iter_unbounce; try_grab_folio_fast |
| loading | program must be sleepable to call sleepable kfunc strnlen_user | 2 | copy_strings; strndup_user |
| loading | recursive call from __btf_same_scalar_layout() to __btf_same_scalar_layout() | 2 | __btf_same_scalar_layout; btf_same_scalar_layout |
| loading | recursive call from __skb_splice_bits() to __skb_splice_bits() | 2 | __skb_splice_bits; skb_splice_bits |
| loading | recursive call from bpf_core_match_member() to bpf_core_match_member() | 2 | bpf_core_calc_relo_insn; bpf_core_match_member |
| loading | recursive call from cell_layout() to cell_layout() | 2 | cell_layout; process_kf_arg_ptr_to_btf_id |
| loading | recursive call from eventfs_set_attrs() to eventfs_set_attrs() | 2 | eventfs_remount; eventfs_set_attrs |
| loading | recursive call from operations_fields() to operations_fields() | 2 | operations_alloc; operations_fields |
| loading | recursive call from parse_probe_arg() to parse_probe_arg() | 2 | parse_probe_arg; traceprobe_parse_probe_arg |
| loading | sleepable global function __copy_siginfo_from_user() called in non-sleepable prog | 2 | __x64_sys_rt_sigqueueinfo; __x64_sys_rt_tgsigqueueinfo |
| loading | sleepable global function __get_old_timespec32() called in non-sleepable prog | 2 | get_old_itimerspec32; get_old_timespec32 |
| loading | sleepable global function __sys_bpf() called in non-sleepable prog | 2 | __x64_sys_bpf; bpf_sys_bpf |
| loading | sleepable global function bpf_raw_tp_link_attach() called in non-sleepable prog | 2 | bpf_raw_tracepoint_open; link_create |
| loading | sleepable global function bpf_test_init() called in non-sleepable prog | 2 | bpf_prog_test_run_flow_dissector; bpf_prog_test_run_xdp |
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
| loading | sleepable global function mem_rw() called in non-sleepable prog | 2 | mem_read; mem_write |
| loading | sleepable global function policy_update() called in non-sleepable prog | 2 | profile_load; profile_replace |
| loading | sleepable global function simple_attr_write_xsigned() called in non-sleepable prog | 2 | simple_attr_write; simple_attr_write_signed |
| loading | sleepable global function vfs_open_tree() called in non-sleepable prog | 2 | __x64_sys_open_tree; __x64_sys_open_tree_attr |
| loading | value -12884901888 makes untrusted_ptr_or_null_ pointer be out of bounds | 2 | perform_atomic_semop; perform_atomic_semop_slow |
| loading | value -17179869184 makes ptr_ pointer be out of bounds | 2 | icl_update_topdown_event; update_saved_topdown_regs |
| loading | value -2302102470656 makes trusted_ptr_or_null_ pointer be out of bounds | 2 | bpf_mark_subprog_exc_cb; sort_subprogs_topo |
| loading | value -558345748480 makes untrusted_ptr_ pointer be out of bounds | 2 | intel_start_scheduling; intel_stop_scheduling |
| loading | value -85899345920 makes untrusted_ptr_ pointer be out of bounds | 2 | __rtnl_unregister_many; trace_event_raw_event_rss_stat |
| loading | value -85899345920 makes untrusted_ptr_or_null_ pointer be out of bounds | 2 | dyn_constraint; ovl_layer_set_xwhiteouts |
| loading | Global function bpf_trace_run12() with 13 > 5 args. Buggy compiler. | 1 | bpf_trace_run12 |
| loading | Global function format_decode() return value not void or scalar. Only those are supported. | 1 | format_decode |
| loading | Global function next_tgid() return value not void or scalar. Only those are supported. | 1 | next_tgid |
| loading | Global function rtnl_fill_ifinfo() with 13 > 5 args. Buggy compiler. | 1 | rtnl_fill_ifinfo |
| loading | R0 invalid mem access 'rdonly_mem_or_null' | 1 | copy_view_bytes |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpus_share_smt |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | free_moved_vector |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22000; 0x1ff8) | 1 | folio_mark_accessed |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22000; 0x1fff) | 1 | put_callchain_entry |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=20482, var_off=(0x0; 0xfff8) | 1 | perf_arch_instruction_pointer |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | ebpfos_ptview_irq_exit |
| loading | R0 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0x1ff) | 1 | acpi_get_ioapic_id |
| loading | R0 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_obj_stack_push |
| loading | R0 is ptr_bio invalid negative access: off=-24 | 1 | iomap_add_to_ioend |
| loading | R0 is ptr_bio_vec invalid variable offset: off=12, var_off=(0x0; 0xffff0) | 1 | __bio_add_page |
| loading | R0 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | blk_dump_rq_flags |
| loading | R0 is ptr_bpf_insn_aux_data invalid variable offset: off=80, var_off=(0x0; 0xfffffffff8) | 1 | sanitize_ptr_alu |
| loading | R0 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move |
| loading | R0 is ptr_btf_id_set8 invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | btf_kfunc_id_set_contains |
| loading | R0 is ptr_btf_struct_metas invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | btf_find_struct_meta |
| loading | R0 is ptr_cpudl_item invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | cpudl_heapify |
| loading | R0 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffc0) | 1 | module_bug_finalize |
| loading | R0 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffffffc0) | 1 | get_next_modinfo |
| loading | R0 is ptr_elf64_shdr invalid variable offset: off=8, var_off=(0x0; 0x3fffc0) | 1 | apply_relocations |
| loading | R0 is ptr_ext4_inode invalid variable offset: off=0, var_off=(0x0; 0x1ffff) | 1 | ext4_iget_extra_inode |
| loading | R0 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | inet_lookup_ifaddr_rcu |
| loading | R0 is ptr_hlist_node invalid negative access: off=-16 | 1 | sock_hash_lookup_elem_raw |
| loading | R0 is ptr_inode invalid negative access: off=-48 | 1 | proc_reg_get_unmapped_area |
| loading | R0 is ptr_inode invalid negative access: off=-96 | 1 | ext4_orphan_cleanup |
| loading | R0 is ptr_irq_info invalid variable offset: off=2, var_off=(0x0; 0xffffffffffffffff) | 1 | pcibios_lookup_irq |
| loading | R0 is ptr_list_head invalid negative access: off=-1 | 1 | madvise_cold_or_pageout_pte_range |
| loading | R0 is ptr_list_head invalid negative access: off=-40 | 1 | cgroup_migrate_add_task |
| loading | R0 is ptr_list_head invalid variable offset: off=32, var_off=(0x0; 0x1ffffffffffffff8) | 1 | pnp_possible_config |
| loading | R0 is ptr_map_range invalid variable offset: off=23, var_off=(0x0; 0xffffffff8) | 1 | split_mem_range |
| loading | R0 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_bind_sb_channel_queue |
| loading | R0 is ptr_nlattr invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | diag_get |
| loading | R0 is ptr_pipe_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff8) | 1 | splice_to_pipe |
| loading | R0 is ptr_rb_node invalid negative access: off=-32 | 1 | anon_vma_interval_tree_insert |
| loading | R0 is ptr_rb_node invalid negative access: off=-56 | 1 | vma_interval_tree_insert |
| loading | R0 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | __change_pid |
| loading | R0 is ptr_topo_scan invalid variable offset: off=36, var_off=(0x0; 0x3fffffffc) | 1 | topology_set_dom |
| loading | R0 is ptr_workqueue_attrs invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | wq_update_node_max_active |
| loading | R0 pointer arithmetic on btf_func_or_null prohibited | 1 | bpf_jit_binary_pack_hdr |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x17000; 0x7f8) | 1 | run_timer_softirq |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | napi_skb_cache_put |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=40, var_off=(0x24c40; 0x318) | 1 | workqueue_softirq_action |
| loading | R1 is ptr_aa_perms invalid variable offset: off=0, var_off=(0x0; 0x3ffffffffc) | 1 | aa_do_perms |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_install_table_with_override |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=20, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_load_namespace |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=26, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_is_table_loaded |
| loading | R1 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0x1ff) | 1 | map_madt_entry |
| loading | R1 is ptr_acpi_walk_state invalid variable offset: off=864, var_off=(0x0; 0x7f8) | 1 | acpi_ds_eval_data_object_operands |
| loading | R1 is ptr_bio invalid negative access: off=-24 | 1 | iomap_split_ioend |
| loading | R1 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | bio_truncate |
| loading | R1 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_find_and_get_req |
| loading | R1 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move_to_free |
| loading | R1 is ptr_bpf_operations_set invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | bpf_operations_set_id |
| loading | R1 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x7; 0x1ffffffff8) | 1 | bpf_remove_insns |
| loading | R1 is ptr_bpf_prog_aux invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 1 | bpf_prog_stream_read |
| loading | R1 is ptr_bpf_reg_state invalid variable offset: off=92, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_graph_node |
| loading | R1 is ptr_bpf_stack_map invalid variable offset: off=360, var_off=(0x0; 0x7fffffff8) | 1 | bpf_stackmap_extract |
| loading | R1 is ptr_bpf_trampoline invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | bpf_trampoline_link_prog |
| loading | R1 is ptr_bpf_verifier_env invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | scc_visit_lookup |
| loading | R1 is ptr_bpf_verifier_env invalid variable offset: off=3256, var_off=(0x0; 0x7fffffffff0) | 1 | bpf_optimize_bpf_loop |
| loading | R1 is ptr_callback_head invalid negative access: off=-136 | 1 | destroy_sched_domains_rcu |
| loading | R1 is ptr_callback_head invalid negative access: off=-16 | 1 | __bpf_tramp_image_put_rcu_tasks |
| loading | R1 is ptr_callback_head invalid negative access: off=-176 | 1 | sk_reuseport_prog_free_rcu |
| loading | R1 is ptr_callback_head invalid negative access: off=-24 | 1 | futex_ref_rcu |
| loading | R1 is ptr_cgroup invalid variable offset: off=776, var_off=(0x0; 0x3fffffff8) | 1 | bpf_cgroup_ancestor |
| loading | R1 is ptr_cpumask_t invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | boot_cpu_hotplug_init |
| loading | R1 is ptr_ctl_table_set invalid negative access: off=-376 | 1 | net_ctl_permissions |
| loading | R1 is ptr_device invalid negative access: off=-168 | 1 | part_inflight_show |
| loading | R1 is ptr_device invalid negative access: off=-184 | 1 | part_size_show |
| loading | R1 is ptr_device invalid negative access: off=-192 | 1 | part_start_show |
| loading | R1 is ptr_device invalid negative access: off=-480 | 1 | operstate_show |
| loading | R1 is ptr_device_driver invalid negative access: off=-48 | 1 | auxiliary_bus_probe |
| loading | R1 is ptr_elevator_queue invalid variable offset: off=0, var_off=(0x0; 0x3f8) | 1 | elv_rqhash_add |
| loading | R1 is ptr_elf64_shdr invalid variable offset: off=16, var_off=(0x0; 0x3fffffffc0) | 1 | module_section_image_symbol |
| loading | R1 is ptr_event_counter invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | acpi_global_event_handler |
| loading | R1 is ptr_ext4_ext_path invalid variable offset: off=0, var_off=(0x0; 0x3ffff0) | 1 | ext4_ext_next_allocated_block |
| loading | R1 is ptr_ext4_ext_path invalid variable offset: off=16, var_off=(0x0; 0x3ffff0) | 1 | ext4_ext_search_right |
| loading | R1 is ptr_ext4_new_group_data invalid variable offset: off=8, var_off=(0x0; 0x3ffffffff0) | 1 | set_flexbg_block_bitmap |
| loading | R1 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_free_space |
| loading | R1 is ptr_fiemap_extent invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff8) | 1 | fiemap_fill_next_extent |
| loading | R1 is ptr_file invalid negative access: off=-656 | 1 | loop_validate_file |
| loading | R1 is ptr_folio invalid variable offset: off=0, var_off=(0x0; 0xfff) | 1 | page_get_link |
| loading | R1 is ptr_fsmap_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffffc0) | 1 | ext4_getfsmap_format |
| loading | R1 is ptr_hlist_node invalid negative access: off=-112 | 1 | __do_wait |
| loading | R1 is ptr_hlist_node invalid negative access: off=-160 | 1 | ovl_drop_nlink |
| loading | R1 is ptr_hlist_node invalid negative access: off=-24 | 1 | inet_bind2_bucket_find |
| loading | R1 is ptr_hlist_node invalid negative access: off=-32 | 1 | fsnotify_update_sb_watchers |
| loading | R1 is ptr_hlist_node invalid negative access: off=-328 | 1 | blk_mq_hctx_notify_online |
| loading | R1 is ptr_hlist_nulls_node invalid variable offset: off=48, var_off=(0x0; 0xfffffff8) | 1 | htab_of_map_free |
| loading | R1 is ptr_hrtimer_cpu_base invalid variable offset: off=184, var_off=(0x200; 0x40) | 1 | hrtimer_bases_first |
| loading | R1 is ptr_inet_bind_hashbucket invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | inet_csk_get_port |
| loading | R1 is ptr_inet_ehash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __inet_lookup_established |
| loading | R1 is ptr_inode invalid negative access: off=-104 | 1 | sockfs_setattr |
| loading | R1 is ptr_inode invalid negative access: off=-143 | 1 | ext4_change_inode_journal_flag |
| loading | R1 is ptr_inode invalid negative access: off=-16 | 1 | shmem_undo_range |
| loading | R1 is ptr_inode invalid negative access: off=-172 | 1 | ext4_flex_group_add |
| loading | R1 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_get_redirect |
| loading | R1 is ptr_inode invalid negative access: off=-624 | 1 | bdev_file_open_by_path |
| loading | R1 is ptr_inode invalid negative access: off=-64 | 1 | proc_fd_link |
| loading | R1 is ptr_inode invalid negative access: off=-648 | 1 | loop_update_limits |
| loading | R1 is ptr_irq_affinity_notify invalid negative access: off=-392 | 1 | netif_napi_irq_notify |
| loading | R1 is ptr_irq_work invalid negative access: off=-16 | 1 | bpf_mem_refill |
| loading | R1 is ptr_irq_work invalid negative access: off=-8 | 1 | free_deferred_objects |
| loading | R1 is ptr_kiocb invalid negative access: off=-8 | 1 | lo_rw_aio_complete |
| loading | R1 is ptr_kioctx_table invalid variable offset: off=24, var_off=(0x0; 0x7fffffff8) | 1 | lookup_ioctx |
| loading | R1 is ptr_kobject invalid negative access: off=-100 | 1 | pci_dev_attrs_are_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-1216 | 1 | netdev_phys_is_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-8 | 1 | wq_sysfs_is_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-86 | 1 | pcie_dev_attrs_are_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-95 | 1 | pci_bridge_attrs_are_visible |
| loading | R1 is ptr_kthread_work invalid negative access: off=-8 | 1 | wait_rcu_exp_gp |
| loading | R1 is ptr_list_head invalid negative access: off=-112 | 1 | blk_mq_alloc_and_init_hctx |
| loading | R1 is ptr_list_head invalid negative access: off=-168 | 1 | get_dominating_id |
| loading | R1 is ptr_list_head invalid negative access: off=-1904 | 1 | css_task_iter_next |
| loading | R1 is ptr_list_head invalid negative access: off=-208 | 1 | netif_close_many |
| loading | R1 is ptr_list_head invalid negative access: off=-36 | 1 | bpf_iter_kmem_cache_next |
| loading | R1 is ptr_list_head invalid negative access: off=-64 | 1 | netns_bpf_link_create |
| loading | R1 is ptr_list_head invalid negative access: off=-72 | 1 | mmb_sync |
| loading | R1 is ptr_list_head invalid negative access: off=-836 | 1 | dequeue_pushable_task |
| loading | R1 is ptr_list_head invalid negative access: off=-860 | 1 | mm_update_next_owner |
| loading | R1 is ptr_list_head invalid variable offset: off=48, var_off=(0x0; 0x1ffffffffffffffc) | 1 | __audit_filter_op |
| loading | R1 is ptr_llist_node invalid negative access: off=-272 | 1 | fqdir_free_fn |
| loading | R1 is ptr_llist_node invalid negative access: off=-8 | 1 | rcu_sr_normal_gp_cleanup_work |
| loading | R1 is ptr_memcg_vmstats invalid variable offset: off=408, var_off=(0x0; 0x7f8) | 1 | memcg_events |
| loading | R1 is ptr_mm_struct invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | get_old_pud |
| loading | R1 is ptr_module_param_attrs invalid variable offset: off=112, var_off=(0x0; 0x3fffffffc0) | 1 | add_sysfs_param |
| loading | R1 is ptr_napi_struct invalid negative access: off=-8 | 1 | virtnet_poll |
| loading | R1 is ptr_napi_struct invalid negative access: off=-96 | 1 | process_backlog |
| loading | R1 is ptr_net invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __unix_find_socket_byname |
| loading | R1 is ptr_net_device invalid variable offset: off=1904, var_off=(0x0; 0xffffffff0) | 1 | dev_xdp_prog_id |
| loading | R1 is ptr_netdev_queue invalid variable offset: off=136, var_off=(0x0; 0xffffffffc0) | 1 | tx_may_stop |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=144, var_off=(0x0; 0xffffffffc0) | 1 | netif_queue_set_napi |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=160, var_off=(0x0; 0xffffffffc0) | 1 | netif_rxq_has_mp |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=168, var_off=(0x0; 0xffffffffc0) | 1 | netif_rxq_has_unreadable_mp |
| loading | R1 is ptr_netlink_table invalid variable offset: off=176, var_off=(0x0; 0xfffff8) | 1 | netlink_connect |
| loading | R1 is ptr_netlink_table invalid variable offset: off=224, var_off=(0x0; 0xfffff8) | 1 | netlink_realloc_groups |
| loading | R1 is ptr_nlattr invalid variable offset: off=0, var_off=(0x0; 0x1fffc) | 1 | nla_find |
| loading | R1 is ptr_ns_common invalid negative access: off=-32 | 1 | ipcns_owner |
| loading | R1 is ptr_ns_common invalid negative access: off=-56 | 1 | utsns_owner |
| loading | R1 is ptr_ns_common invalid negative access: off=-88 | 1 | netns_owner |
| loading | R1 is ptr_partial_page invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | buffer_spd_release |
| loading | R1 is ptr_pid invalid variable offset: off=128, var_off=(0x0; 0xffffffff0) | 1 | propagate_has_child_subreaper |
| loading | R1 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 1 | pid_task |
| loading | R1 is ptr_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | x86_pmu_event_init |
| loading | R1 is ptr_rb_node invalid negative access: off=-104 | 1 | elv_rb_find |
| loading | R1 is ptr_rb_node invalid negative access: off=-124 | 1 | proc_readdir_de |
| loading | R1 is ptr_rb_node invalid negative access: off=-136 | 1 | vma_interval_tree_augment_rotate |
| loading | R1 is ptr_rb_node invalid negative access: off=-56 | 1 | vma_interval_tree_iter_first |
| loading | R1 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_earliest_pushable_dl_task |
| loading | R1 is ptr_receive_queue invalid variable offset: off=752, var_off=(0x0; 0x7ffffc0) | 1 | virtnet_send_rx_ctrl_coal_vq_cmd |
| loading | R1 is ptr_root_domain invalid variable offset: off=176, var_off=(0x0; 0x1ffffff8) | 1 | pull_rt_task |
| loading | R1 is ptr_saved invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff0) | 1 | put_link |
| loading | R1 is ptr_scatterlist invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 1 | sg_init_table |
| loading | R1 is ptr_sched_group invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | sched_balance_find_dst_cpu |
| loading | R1 is ptr_send_queue invalid variable offset: off=700, var_off=(0x0; 0x7fffff8) | 1 | virtnet_send_tx_ctrl_coal_vq_cmd |
| loading | R1 is ptr_smp_text_poke_loc invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | smp_text_poke_int3_handler |
| loading | R1 is ptr_sock invalid variable offset: off=64, var_off=(0x0; 0x1ffffff8) | 1 | sock_enable_timestamp |
| loading | R1 is ptr_spinlock invalid negative access: off=-4 | 1 | __futex_unqueue |
| loading | R1 is ptr_swevent_hlist invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | perf_swevent_add |
| loading | R1 is ptr_task_struct invalid variable offset: off=1208, var_off=(0x0; 0xffffffff0) | 1 | transfer_pid |
| loading | R1 is ptr_task_struct invalid variable offset: off=2378, var_off=(0x0; 0x7fff8) | 1 | x86_fsgsbase_read_task |
| loading | R1 is ptr_task_struct invalid variable offset: off=2432, var_off=(0x0; 0x18) | 1 | ptrace_get_debugreg |
| loading | R1 is ptr_timer_base invalid variable offset: off=112, var_off=(0x0; 0x7fffffff8) | 1 | enqueue_timer |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_consume |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_peek |
| loading | R1 is ptr_uart_state invalid variable offset: off=0, var_off=(0x0; 0x1fffffffff0) | 1 | serial_core_unregister_port |
| loading | R1 is ptr_udp_hslot invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | udp_v4_early_demux |
| loading | R1 is ptr_upper_chunk invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | trace_pid_list_clear |
| loading | R1 is ptr_vring_desc invalid variable offset: off=14, var_off=(0x0; 0x7fff0) | 1 | virtqueue_poll |
| loading | R1 is ptr_vring_desc_state_split invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | detach_buf_split_in_order |
| loading | R1 is ptr_wait_queue_entry invalid negative access: off=-672 | 1 | unix_dgram_peer_wake_relay |
| loading | R1 is ptr_work_struct invalid negative access: off=-16 | 1 | purge_vmap_node |
| loading | R1 is ptr_work_struct invalid negative access: off=-176 | 1 | bpf_prog_put_deferred |
| loading | R1 is ptr_work_struct invalid negative access: off=-32 | 1 | prog_array_map_clear_deferred |
| loading | R1 is ptr_work_struct invalid negative access: off=-48 | 1 | mb_cache_shrink_worker |
| loading | R1 is ptr_work_struct invalid negative access: off=-64 | 1 | iomap_dio_complete_work |
| loading | R1 is ptr_work_struct invalid negative access: off=-80 | 1 | bpf_wq_work |
| loading | R1 is ptr_x86_hybrid_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | intel_pmu_filter |
| loading | R1 pointer arithmetic on btf_func_or_null prohibited | 1 | bpf_jit_free |
| loading | R1 pointer \|= pointer prohibited | 1 | vma_merge_new_range |
| loading | R12 32-bit pointer arithmetic prohibited | 1 | bpf_modify_return_test2 |
| loading | R12 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | follow_pfnmap_start |
| loading | R12 is ptr_bio invalid negative access: off=-48 | 1 | __blkdev_direct_IO |
| loading | R12 is ptr_buffer_data_page invalid variable offset: off=16, var_off=(0x0; 0xffffffff) | 1 | rb_buffer_peek |
| loading | R12 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffc0) | 1 | native_kop_rmw_recovery |
| loading | R12 is ptr_gro_node invalid variable offset: off=0, var_off=(0x0; 0xf8) | 1 | dev_gro_receive |
| loading | R12 is ptr_hrtimer invalid negative access: off=-288 | 1 | napi_watchdog |
| loading | R12 is ptr_inode invalid negative access: off=-56 | 1 | ext4_fc_init_inode |
| loading | R12 is ptr_key_vector invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | fib_trie_get_next |
| loading | R12 is ptr_list_head invalid negative access: off=-16 | 1 | count_mounts |
| loading | R12 is ptr_list_head invalid negative access: off=-160 | 1 | netdev_get_by_flags_rcu |
| loading | R12 is ptr_list_head invalid negative access: off=-32 | 1 | cgroup_path_ns_locked |
| loading | R12 is ptr_list_head invalid negative access: off=-8 | 1 | dev_cpu_dead |
| loading | R12 is ptr_module invalid variable offset: off=320, var_off=(0x0; 0x7f8) | 1 | move_module |
| loading | R12 is ptr_netdev_queue invalid variable offset: off=144, var_off=(0x0; 0x7fffffffc0) | 1 | virtnet_tx_wake_queue |
| loading | R12 is ptr_netlink_table invalid variable offset: off=40, var_off=(0x0; 0xfffff8) | 1 | netlink_insert |
| loading | R12 is ptr_rb_node invalid negative access: off=-16 | 1 | ns_tree_lookup_rcu |
| loading | R12 is ptr_rb_node invalid negative access: off=-568 | 1 | bpf_ksym_find |
| loading | R12 pointer arithmetic with >>= operator prohibited | 1 | lookup_nulls_elem_raw |
| loading | R2 bitwise operator &= on pointer prohibited | 1 | copy_user_flushcache |
| loading | R2 invalid mem access 'btf_func' | 1 | tcp_rcv_synrecv_state_fastopen |
| loading | R2 invalid mem access 'rdonly_mem_or_null' | 1 | bin2hex |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | find_later_rq |
| loading | R2 is ptr_acpi_generic_state invalid variable offset: off=16, var_off=(0x0; 0x38) | 1 | acpi_ds_result_push |
| loading | R2 is ptr_acpi_table_desc invalid variable offset: off=20, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_parse_root_table |
| loading | R2 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_call_control_method |
| loading | R2 is ptr_arg_track invalid variable offset: off=9, var_off=(0x0; 0xffffffffe) | 1 | clear_stack_for_all_offs |
| loading | R2 is ptr_backtrack_state invalid variable offset: off=12, var_off=(0x0; 0x3fc) | 1 | bpf_bt_sync_linked_regs |
| loading | R2 is ptr_bio invalid negative access: off=-24 | 1 | iomap_init_ioend |
| loading | R2 is ptr_blk_mq_ctx invalid variable offset: off=68, var_off=(0x0; 0x1fffe) | 1 | blk_mq_dequeue_from_ctx |
| loading | R2 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_rq_ctx_init |
| loading | R2 is ptr_bpf_insn_aux_data invalid variable offset: off=92, var_off=(0x0; 0xfffffffff8) | 1 | bpf_patch_insn_data |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | bpf_free_kfunc_btf_tab |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=16, var_off=(0x0; 0xffffffff8) | 1 | find_kfunc_desc_btf |
| loading | R2 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | bpf_selem_unlink_storage_nolock_misc |
| loading | R2 is ptr_bpf_map invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_push_elem |
| loading | R2 is ptr_bpf_native_abi invalid variable offset: off=36, var_off=(0x0; 0xff0) | 1 | bpf_native_abi_plan |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | bpf_prepare_filter |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=96, var_off=(0x0; 0x7fffffff8) | 1 | bpf_patch_insn_single |
| loading | R2 is ptr_bpf_prog_aux invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 1 | bpf_stream_stage_commit |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | mark_btf_ld_reg |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=88, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_unknown |
| loading | R2 is ptr_bpf_stack_map invalid variable offset: off=360, var_off=(0x0; 0x7fffffff8) | 1 | stack_map_delete_elem |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=3310, var_off=(0x0; 0x7fffffffff0) | 1 | check_fastcall_stack_contract |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=64, var_off=(0x0; 0x3fffffffff0) | 1 | check_max_stack_depth |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=80, var_off=(0x0; 0x7fffffff8) | 1 | __add_used_map |
| loading | R2 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | process_iter_next_call |
| loading | R2 is ptr_btf_kfunc_kop_set invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | btf_kfunc_kop_set_contains |
| loading | R2 is ptr_cpuinfo_x86 invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | check_cpufeature_deps |
| loading | R2 is ptr_cpumask_t invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | notify_cpu_starting |
| loading | R2 is ptr_device invalid negative access: off=-152 | 1 | pci_sort_bf_cmp |
| loading | R2 is ptr_device invalid negative access: off=-492 | 1 | acpi_init_device_object |
| loading | R2 is ptr_device_driver invalid negative access: off=-24 | 1 | platform_shutdown |
| loading | R2 is ptr_device_driver invalid negative access: off=-56 | 1 | pnp_bus_match |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=32, var_off=(0x0; 0x3fffffffc0) | 1 | module_section_image_finalize |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=4, var_off=(0x0; 0x3fffc0) | 1 | native_kop_rel_endpoint |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=56, var_off=(0x0; 0x3fffc0) | 1 | is_core_symbol |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=8, var_off=(0x0; 0x3fffc0) | 1 | native_kop_call_at |
| loading | R2 is ptr_execmem_info invalid variable offset: off=44, var_off=(0x0; 0x3ffffffff0) | 1 | execmem_is_rox |
| loading | R2 is ptr_fsnotify_event invalid variable offset: off=0, var_off=(0x0; 0x3ff) | 1 | fanotify_merge |
| loading | R2 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __inet_insert_ifa |
| loading | R2 is ptr_hlist_node invalid negative access: off=-24 | 1 | ping_get_port |
| loading | R2 is ptr_hlist_node invalid negative access: off=-48 | 1 | ip_fib_check_default |
| loading | R2 is ptr_hlist_node invalid negative access: off=-8 | 1 | __send_signal_locked |
| loading | R2 is ptr_htab_elem invalid variable offset: off=0, var_off=(0x0; 0x1fffffff8) | 1 | __bpf_hash_map_seq_show |
| loading | R2 is ptr_inode invalid negative access: off=-152 | 1 | find_group_orlov |
| loading | R2 is ptr_inode invalid negative access: off=-220 | 1 | ext4_ext_tree_init |
| loading | R2 is ptr_inode invalid negative access: off=-48 | 1 | proc_get_link |
| loading | R2 is ptr_inode invalid negative access: off=-624 | 1 | blkdev_mmap_prepare |
| loading | R2 is ptr_inode invalid negative access: off=-8 | 1 | proc_ns_get_link |
| loading | R2 is ptr_inode invalid negative access: off=-96 | 1 | unix_get_socket |
| loading | R2 is ptr_irq_work invalid negative access: off=-16 | 1 | worker_for_call_rcu |
| loading | R2 is ptr_list_head invalid negative access: off=-160 | 1 | cgroup_migrate_execute |
| loading | R2 is ptr_list_head invalid negative access: off=-200 | 1 | nr_blockdev_pages |
| loading | R2 is ptr_list_head invalid negative access: off=-30 | 1 | dev_add_offload |
| loading | R2 is ptr_list_head invalid negative access: off=-36 | 1 | kmem_cache_iter_seq_start |
| loading | R2 is ptr_list_head invalid negative access: off=-4 | 1 | netif_napi_add_weight_locked |
| loading | R2 is ptr_list_head invalid negative access: off=-56 | 1 | locks_move_blocks |
| loading | R2 is ptr_list_head invalid negative access: off=-64 | 1 | __clocksource_watchdog_kthread |
| loading | R2 is ptr_list_head invalid negative access: off=-860 | 1 | current_is_single_threaded |
| loading | R2 is ptr_llist_node invalid negative access: off=-136 | 1 | blk_complete_reqs |
| loading | R2 is ptr_llist_node invalid negative access: off=-272 | 1 | free_ipc |
| loading | R2 is ptr_memblock_region invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | __next_mem_range_rev |
| loading | R2 is ptr_mq_inflight invalid variable offset: off=8, var_off=(0x0; 0x4) | 1 | blk_mq_check_in_driver |
| loading | R2 is ptr_net_device invalid variable offset: off=128, var_off=(0x0; 0x7fffffff8) | 1 | clean_xps_maps |
| loading | R2 is ptr_netdev_queue invalid variable offset: off=112, var_off=(0x0; 0xffffffffc0) | 1 | xps_cpus_show |
| loading | R2 is ptr_netlink_table invalid variable offset: off=160, var_off=(0x0; 0xfffff8) | 1 | __netlink_clear_multicast_users |
| loading | R2 is ptr_netlink_table invalid variable offset: off=176, var_off=(0x0; 0xfffff8) | 1 | netlink_sendmsg |
| loading | R2 is ptr_netlink_table invalid variable offset: off=224, var_off=(0x0; 0x1ff8) | 1 | netlink_create |
| loading | R2 is ptr_pci_dev invalid variable offset: off=1440, var_off=(0x0; 0x3fffffffc) | 1 | pci_restore_config_space_range |
| loading | R2 is ptr_pci_saved_state invalid variable offset: off=4, var_off=(0x0; 0x1ffffffff) | 1 | pci_load_saved_state |
| loading | R2 is ptr_pglist_data invalid variable offset: off=0, var_off=(0x0; 0x3ffffffffc0) | 1 | wakeup_kswapd |
| loading | R2 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0x7ffffffffc0) | 1 | has_managed_zone |
| loading | R2 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 1 | posixtimer_send_sigqueue |
| loading | R2 is ptr_pid invalid variable offset: off=8, var_off=(0x0; 0x1ffffffff0) | 1 | free_pid |
| loading | R2 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | splice_from_pipe_next |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0x3ff8) | 1 | x86_setup_perfctr |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | lnl_latency_data |
| loading | R2 is ptr_pool_workqueue invalid variable offset: off=28, var_off=(0x0; 0x3c) | 1 | pwq_dec_nr_in_flight |
| loading | R2 is ptr_rb_node invalid negative access: off=-8 | 1 | find_vmap_area_exceed_addr_lock |
| loading | R2 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_next_pushable_dl_task |
| loading | R2 is ptr_sbitmap_word invalid variable offset: off=0, var_off=(0x40; 0x7fffffff80) | 1 | sbitmap_find_bit |
| loading | R2 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | change_pid |
| loading | R2 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0xffffffff) | 1 | __hvc_poll |
| loading | R2 is ptr_udp_hslot_main invalid variable offset: off=16, var_off=(0x0; 0x1fffffffe0) | 1 | __udp4_lib_lookup |
| loading | R2 is ptr_vring_desc invalid variable offset: off=0, var_off=(0x0; 0xffff0) | 1 | virtqueue_add_indirect_packed |
| loading | R2 is ptr_vring_desc invalid variable offset: off=14, var_off=(0x0; 0x7fff0) | 1 | virtqueue_enable_cb_delayed_packed |
| loading | R2 is ptr_vring_desc_extra invalid variable offset: off=14, var_off=(0x0; 0xffffffff0) | 1 | virtqueue_detach_unused_buf_split |
| loading | R2 is ptr_work_struct invalid negative access: off=-8 | 1 | delayed_vfree_work |
| loading | R2 pointer &= pointer prohibited | 1 | sock_hash_update_common |
| loading | R2 pointer += pointer prohibited | 1 | get_dirent_tail |
| loading | R2 pointer arithmetic with *= operator prohibited | 1 | iunique |
| loading | R2 pointer arithmetic with >>= operator prohibited | 1 | slow_virt_to_phys |
| loading | R3 bitwise operator \|= on pointer prohibited | 1 | ww_mutex_trylock |
| loading | R3 invalid mem access 'rdonly_mem_or_null' | 1 | text_poke_early |
| loading | R3 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | vmpressure_register_event |
| loading | R3 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | ebpfos_ptview_mm_free |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | sched_balance_rq |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | intel_pmu_disable_event |
| loading | R3 is ptr_aa_label invalid variable offset: off=80, var_off=(0x0; 0x3fffffff8) | 1 | seq_ns_nsstacked_show |
| loading | R3 is ptr_acpi_generic_state invalid variable offset: off=16, var_off=(0x0; 0x38) | 1 | acpi_ds_result_pop |
| loading | R3 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | bio_split_io_at |
| loading | R3 is ptr_blk_mq_ctx invalid variable offset: off=68, var_off=(0x0; 0x1fffe) | 1 | blk_mq_hctx_mark_pending |
| loading | R3 is ptr_blk_mq_tag_set invalid variable offset: off=8, var_off=(0x0; 0xffff0) | 1 | blk_mq_cpu_mapped_to_hctx |
| loading | R3 is ptr_bpf_bloom_filter invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_peek_elem |
| loading | R3 is ptr_bpf_func_info invalid variable offset: off=4, var_off=(0x0; 0x7fffffff8) | 1 | bpf_verifier_subprog_name |
| loading | R3 is ptr_bpf_mprog_entry invalid variable offset: off=0, var_off=(0x0; 0x1f8) | 1 | bpf_mprog_attach |
| loading | R3 is ptr_bpf_verifier_env invalid variable offset: off=8, var_off=(0x0; 0x7fffffffff0) | 1 | add_subprog_and_kfunc |
| loading | R3 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x3fffffff8) | 1 | widen_imprecise_scalars |
| loading | R3 is ptr_btf_id_dtor_kfunc_tab invalid variable offset: off=0, var_off=(0x4; 0x3fffffff8) | 1 | btf_find_dtor_kfunc |
| loading | R3 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 1 | btf_struct_resolve |
| loading | R3 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | btf_resolve |
| loading | R3 is ptr_cpumap invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | matrix_alloc_area |
| loading | R3 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | assign_cpus_to_groups |
| loading | R3 is ptr_cpumask_t invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | cacheinfo_cpu_pre_down |
| loading | R3 is ptr_cpupri invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpupri_set |
| loading | R3 is ptr_device invalid negative access: off=-376 | 1 | acpi_device_set_power |
| loading | R3 is ptr_device_driver invalid negative access: off=-8 | 1 | acpi_notify_device |
| loading | R3 is ptr_elf64_shdr invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | native_section_name |
| loading | R3 is ptr_elf64_shdr invalid variable offset: off=16, var_off=(0x0; 0x3fffffffc0) | 1 | add_kallsyms |
| loading | R3 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffc0) | 1 | module_finalize |
| loading | R3 is ptr_elf64_sym invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | native_symbol_name |
| loading | R3 is ptr_ext4_group_info invalid variable offset: off=88, var_off=(0x0; 0x4) | 1 | ext4_mb_mark_free_simple |
| loading | R3 is ptr_fwnode_handle invalid negative access: off=-8 | 1 | pci_acpi_program_hp_params |
| loading | R3 is ptr_hlist_node invalid negative access: off=-216 | 1 | bio_cpu_dead |
| loading | R3 is ptr_hlist_node invalid negative access: off=-240 | 1 | will_become_orphaned_pgrp |
| loading | R3 is ptr_hlist_node invalid negative access: off=-6 | 1 | inet_bind2_bucket_destroy |
| loading | R3 is ptr_hlist_node invalid variable offset: off=-56, var_off=(0x0; 0x1ffffff8) | 1 | trace_rb_cpu_prepare |
| loading | R3 is ptr_hrtimer_cpu_base invalid variable offset: off=0, var_off=(0xa0; 0x40) | 1 | __hrtimer_run_queues |
| loading | R3 is ptr_inode invalid negative access: off=-144 | 1 | ext4_iomap_begin |
| loading | R3 is ptr_inode invalid negative access: off=-218 | 1 | ext4_ext_check_inode |
| loading | R3 is ptr_inode invalid negative access: off=-24 | 1 | ovl_set_redirect |
| loading | R3 is ptr_inode invalid negative access: off=-8 | 1 | ovl_set_impure |
| loading | R3 is ptr_insn invalid variable offset: off=8, var_off=(0x0; 0xff) | 1 | insn_is_nop |
| loading | R3 is ptr_list_head invalid negative access: off=-144 | 1 | trace_kprobe_on_func_entry |
| loading | R3 is ptr_list_head invalid negative access: off=-232 | 1 | srcu_init |
| loading | R3 is ptr_list_head invalid negative access: off=-288 | 1 | process_shares_mm |
| loading | R3 is ptr_list_head invalid negative access: off=-8 | 1 | lookup_module_symbol_name |
| loading | R3 is ptr_list_head invalid negative access: off=-88 | 1 | __kmem_cache_create_args |
| loading | R3 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netif_set_real_num_tx_queues |
| loading | R3 is ptr_netdev_queue invalid variable offset: off=112, var_off=(0x0; 0xffffffffc0) | 1 | traffic_class_show |
| loading | R3 is ptr_netlink_policy_dump_state invalid variable offset: off=16, var_off=(0x0; 0xffffffff0) | 1 | netlink_policy_dump_write |
| loading | R3 is ptr_netlink_table invalid variable offset: off=160, var_off=(0x0; 0xfffff8) | 1 | netlink_update_subscriptions |
| loading | R3 is ptr_nlmsghdr invalid variable offset: off=0, var_off=(0x0; 0x1fffc) | 1 | neigh_delete |
| loading | R3 is ptr_pci_dev invalid negative access: off=-8 | 1 | acpi_pci_config_space_access |
| loading | R3 is ptr_pci_dev invalid variable offset: off=24, var_off=(0x10; 0x7c0) | 1 | pci_ea_init |
| loading | R3 is ptr_perf_event invalid variable offset: off=376, var_off=(0x0; 0xffffff8) | 1 | intel_pmu_enable_event |
| loading | R3 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 1 | adjust_managed_page_count |
| loading | R3 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | copy_process |
| loading | R3 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 1 | f_getown |
| loading | R3 is ptr_pipe_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff8) | 1 | add_to_pipe |
| loading | R3 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | intel_pmu_cpu_dead |
| loading | R3 is ptr_pmu invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 1 | get_data_src |
| loading | R3 is ptr_root_domain invalid variable offset: off=32, var_off=(0x0; 0x1ffffff8) | 1 | rq_attach_root |
| loading | R3 is ptr_rule_generation invalid variable offset: off=288, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_task_table |
| loading | R3 is ptr_rule_generation invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_operations |
| loading | R3 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | attach_pid |
| loading | R3 is ptr_simple_xattr invalid variable offset: off=8, var_off=(0x0; 0xffffffffffffffff) | 1 | simple_xattr_add |
| loading | R3 is ptr_slab_sheaf invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | kmem_cache_alloc_from_sheaf_noprof |
| loading | R3 is ptr_table_header invalid variable offset: off=12, var_off=(0x0; 0x3fffffffc) | 1 | aa_match_to_prot |
| loading | R3 is ptr_task_struct invalid variable offset: off=0, var_off=(0x580; 0x78) | 1 | posix_cpu_timer_set |
| loading | R3 is ptr_topa invalid negative access: off=-8 | 1 | topa_insert_table |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff) | 1 | tty_prepare_flip_string |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0x1ffffffff) | 1 | uart_insert_char |
| loading | R3 is ptr_watchdog_cpu_data invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | watchdog_check_skew |
| loading | R3 is ptr_writeback_control invalid variable offset: off=48, var_off=(0x0; 0x7f8) | 1 | writeback_iter |
| loading | R3 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_del_exclusive |
| loading | R3 is ptr_xa_node invalid variable offset: off=0, var_off=(0x200; 0x78) | 1 | xas_store |
| loading | R3 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xffffffff8) | 1 | xas_get_mark |
| loading | R3 is ptr_zone invalid variable offset: off=256, var_off=(0x0; 0x3ffffffff8) | 1 | try_to_claim_block |
| loading | R3 min value is negative, either use unsigned index or do a if (index >=0) check. | 1 | pidfs_remove_pid |
| loading | R3 pointer += pointer prohibited | 1 | resume_singlestep |
| loading | R3 pointer arithmetic with <<= operator prohibited | 1 | kernel_init_pages |
| loading | R3 unbounded memory access, use 'var &= const' or 'if (var < const)' | 1 | bpf_probe_read_kernel |
| loading | R4 bitwise operator &= on pointer prohibited | 1 | arch_wb_cache_pmem |
| loading | R4 invalid mem access 'ptr_or_null_' | 1 | trace_event_update_all |
| loading | R4 is ptr_acpi_device invalid variable offset: off=256, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_dev_pm_explicit_set |
| loading | R4 is ptr_address_space invalid negative access: off=-1 | 1 | page_address_in_vma |
| loading | R4 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | blk_update_request |
| loading | R4 is ptr_bpf_insn_aux_data invalid variable offset: off=0, var_off=(0x0; 0xfffffffff8) | 1 | save_aux_ptr_type |
| loading | R4 is ptr_btf_record invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff0) | 1 | btf_record_find |
| loading | R4 is ptr_cea_exception_stacks invalid negative access: off=-16 | 1 | get_stack_info_noinstr |
| loading | R4 is ptr_cpumask_t invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | apic_send_nmi_to_offline_cpu |
| loading | R4 is ptr_device_driver invalid negative access: off=-96 | 1 | match_id |
| loading | R4 is ptr_ext4_group_info invalid variable offset: off=88, var_off=(0x0; 0x7fc) | 1 | mb_set_largest_free_order |
| loading | R4 is ptr_genl_small_ops invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | genl_op_from_small |
| loading | R4 is ptr_hlist_node invalid negative access: off=-40 | 1 | __fsnotify_recalc_mask |
| loading | R4 is ptr_inode invalid negative access: off=-108 | 1 | memfd_add_seals |
| loading | R4 is ptr_inode invalid negative access: off=-144 | 1 | ext4_rename2 |
| loading | R4 is ptr_inode invalid negative access: off=-224 | 1 | swap_inode_data |
| loading | R4 is ptr_inode invalid negative access: off=-656 | 1 | force_page_cache_ra |
| loading | R4 is ptr_kioctx_table invalid variable offset: off=24, var_off=(0x0; 0x7fffffff8) | 1 | kill_ioctx |
| loading | R4 is ptr_list_head invalid negative access: off=-1 | 1 | copy_page_to_iter_nofault |
| loading | R4 is ptr_lruvec invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | isolate_lru_folios |
| loading | R4 is ptr_netdev_queue invalid variable offset: off=112, var_off=(0x0; 0xffffc0) | 1 | __netif_set_xps_queue |
| loading | R4 is ptr_netdev_rx_queue invalid variable offset: off=168, var_off=(0x0; 0xffffffffc0) | 1 | __netif_mp_open_rxq |
| loading | R4 is ptr_rb_node invalid negative access: off=-104 | 1 | elv_rb_add |
| loading | R4 is ptr_rb_node invalid negative access: off=-16 | 1 | ns_cmp_unified |
| loading | R4 is ptr_rb_node invalid negative access: off=-56 | 1 | ns_cmp |
| loading | R4 is ptr_rb_node invalid negative access: off=-96 | 1 | ns_cmp_owner |
| loading | R4 is ptr_rule_generation invalid variable offset: off=552, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_bind_view |
| loading | R4 is ptr_saved_cmdlines_buffer invalid variable offset: off=0, var_off=(0x0; 0x1fffc) | 1 | trace_save_cmdline |
| loading | R4 is ptr_sem_array invalid variable offset: off=256, var_off=(0x0; 0x3fffc0) | 1 | do_smart_wakeup_zero |
| loading | R4 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x100; 0x78) | 1 | posix_cpu_timer_del |
| loading | R4 is ptr_sk_buff invalid variable offset: off=0, var_off=(0x4c; 0x2) | 1 | ipv6_gro_receive |
| loading | R4 is ptr_sk_msg invalid variable offset: off=24, var_off=(0x0; 0x1ffffff8) | 1 | sk_psock_msg_verdict |
| loading | R4 is ptr_sock invalid variable offset: off=1500, var_off=(0x0; 0x3fc) | 1 | tcp_chrono_stop |
| loading | R4 is ptr_trace_iterator invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | print_trace_fmt |
| loading | R4 is ptr_user_namespace invalid variable offset: off=680, var_off=(0x0; 0x7fffffff8) | 1 | inc_ucount |
| loading | R4 is ptr_vring_desc_extra invalid variable offset: off=14, var_off=(0x0; 0xffff0) | 1 | virtqueue_detach_unused_buf_packed |
| loading | R4 is ptr_vring_used invalid variable offset: off=4, var_off=(0x0; 0x7fffffff8) | 1 | virtqueue_kick_prepare_split |
| loading | R4 is ptr_xa_node invalid variable offset: off=48, var_off=(0x0; 0x1f8) | 1 | next_uptodate_folio |
| loading | R4 pointer arithmetic with <<= operator prohibited | 1 | wake_up_bit |
| loading | R5 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | napi_skb_cache_get_bulk |
| loading | R5 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | __bio_advance |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=340, var_off=(0x0; 0xfffffffff8) | 1 | bpf_jit_find_kfunc_model |
| loading | R5 is ptr_bpf_line_info invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | bpf_prog_fill_jited_linfo |
| loading | R5 is ptr_bpf_liveness invalid variable offset: off=2048, var_off=(0x0; 0x7fffffff8) | 1 | bpf_stack_slot_alive |
| loading | R5 is ptr_bpf_verifier_log invalid variable offset: off=36, var_off=(0x0; 0x3ff) | 1 | bpf_verifier_vlog |
| loading | R5 is ptr_btf_type invalid variable offset: off=0, var_off=(0x0; 0xffffc) | 1 | btf_datasec_resolve |
| loading | R5 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | env_stack_push |
| loading | R5 is ptr_bts_buffer invalid variable offset: off=80, var_off=(0x0; 0x1fffffffe0) | 1 | bts_buffer_reset |
| loading | R5 is ptr_buffer_data_page invalid variable offset: off=16, var_off=(0x0; 0xffffffff) | 1 | rb_iter_head_event |
| loading | R5 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ff8) | 1 | x86_match_cpu |
| loading | R5 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffffffffffff8) | 1 | assign_vector_locked |
| loading | R5 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0xffffff8) | 1 | css_rstat_updated |
| loading | R5 is ptr_entry_native_slot invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff8) | 1 | entry_prepare |
| loading | R5 is ptr_event_counter invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | counter_show |
| loading | R5 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | skb_do_redirect |
| loading | R5 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | fib_sync_down_addr |
| loading | R5 is ptr_inode invalid negative access: off=-648 | 1 | blkdev_uring_cmd |
| loading | R5 is ptr_inode invalid negative access: off=-656 | 1 | blkdev_ioctl |
| loading | R5 is ptr_inode invalid negative access: off=-664 | 1 | blkdev_read_iter |
| loading | R5 is ptr_inode invalid negative access: off=-88 | 1 | shmem_swap_usage |
| loading | R5 is ptr_kern_ipc_perm invalid variable offset: off=12, var_off=(0x0; 0xffffffffffffffff) | 1 | ipc_addid |
| loading | R5 is ptr_list_head invalid negative access: off=-1228 | 1 | seccomp_attach_filter |
| loading | R5 is ptr_list_head invalid negative access: off=-16 | 1 | plist_del |
| loading | R5 is ptr_list_head invalid negative access: off=-24 | 1 | tcp_ca_find |
| loading | R5 is ptr_list_head invalid negative access: off=-32 | 1 | cgroup_migrate_add_src |
| loading | R5 is ptr_mrrm_mem_range_entry invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | acpi_parse_mrrm |
| loading | R5 is ptr_net_device invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | dev_addr_mod |
| loading | R5 is ptr_netdev_rx_queue invalid variable offset: off=160, var_off=(0x0; 0x7fffffffc0) | 1 | dev_get_min_mp_channel_count |
| loading | R5 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | page_pool_refill_alloc_cache |
| loading | R5 is ptr_sem_array invalid variable offset: off=288, var_off=(0x0; 0x3fffc0) | 1 | sem_unlock |
| loading | R5 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_poll_wait |
| loading | R5 is ptr_ucounts invalid variable offset: off=152, var_off=(0x0; 0x7fffffff8) | 1 | is_rlimit_overlimit |
| loading | R5 is ptr_ucounts invalid variable offset: off=56, var_off=(0x0; 0x7fffffff8) | 1 | dec_ucount |
| loading | R5 is ptr_vring_desc_state_split invalid variable offset: off=16, var_off=(0x0; 0x1ffff8) | 1 | update_last_used_idx_packed |
| loading | R5 pointer arithmetic on untrusted_btf_func_or_null prohibited | 1 | bpf_arch_poke_desc_update |
| loading | R6 invalid mem access 'rdonly_mem_or_null' | 1 | hex2bin |
| loading | R6 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | perf_kprobe_init |
| loading | R6 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | __apply_to_page_range |
| loading | R6 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | __alloc_skb |
| loading | R6 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | ebpfos_ptview_irq_enter |
| loading | R6 is ptr_acpi_table_desc invalid variable offset: off=16, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_parse_fadt |
| loading | R6 is ptr_arg_track invalid variable offset: off=8, var_off=(0x0; 0x1fffffffe) | 1 | fill_from_stack |
| loading | R6 is ptr_bio invalid negative access: off=-64 | 1 | blkdev_bio_end_io_async |
| loading | R6 is ptr_bpf_mprog_bundle invalid variable offset: off=7, var_off=(0x0; 0x3f8) | 1 | bpf_mprog_detach |
| loading | R6 is ptr_bpf_verifier_env invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 1 | bpf_compute_subprog_arg_access |
| loading | R6 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | check_stack_write |
| loading | R6 is ptr_callback_head invalid negative access: off=-104 | 1 | kernfs_free_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-12 | 1 | bpf_ebpfos_map_external_put_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-136 | 1 | __d_free_external |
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
| loading | R6 is ptr_device invalid negative access: off=-64 | 1 | pci_device_remove |
| loading | R6 is ptr_dir_context invalid negative access: off=-16 | 1 | ovl_fill_real |
| loading | R6 is ptr_dx_frame invalid negative access: off=-8 | 1 | ext4_htree_next_block |
| loading | R6 is ptr_elf64_shdr invalid variable offset: off=32, var_off=(0x0; 0x3fffffffc0) | 1 | simplify_symbols |
| loading | R6 is ptr_elf64_shdr invalid variable offset: off=4, var_off=(0x0; 0x3fffffffc0) | 1 | native_kop_preserving_alternatives |
| loading | R6 is ptr_elf64_shdr invalid variable offset: off=8, var_off=(0x0; 0x3fffffffc0) | 1 | layout_symtab |
| loading | R6 is ptr_fanotify_event invalid variable offset: off=1, var_off=(0x0; 0x3ff) | 1 | fanotify_event_len |
| loading | R6 is ptr_fwnode_handle invalid negative access: off=-16 | 1 | acpi_fwnode_get_name |
| loading | R6 is ptr_hlist_node invalid negative access: off=-24 | 1 | inet_bhash2_addr_any_conflict |
| loading | R6 is ptr_hlist_node invalid negative access: off=-40 | 1 | printk_kthreads_check_locked |
| loading | R6 is ptr_hlist_node invalid negative access: off=-56 | 1 | bpf_trampoline_update |
| loading | R6 is ptr_hrtimer invalid negative access: off=-1712 | 1 | tcp_compressed_ack_kick |
| loading | R6 is ptr_hrtimer invalid negative access: off=-200 | 1 | perf_swevent_hrtimer |
| loading | R6 is ptr_hrtimer invalid negative access: off=-56 | 1 | perf_mux_hrtimer_handler |
| loading | R6 is ptr_hrtimer invalid negative access: off=-8 | 1 | tick_nohz_handler |
| loading | R6 is ptr_inode invalid negative access: off=-108 | 1 | shmem_setattr |
| loading | R6 is ptr_inode invalid negative access: off=-168 | 1 | ext4_ext_swap_inode_data |
| loading | R6 is ptr_inode invalid negative access: off=-24 | 1 | ovl_inode_init |
| loading | R6 is ptr_inode invalid negative access: off=-656 | 1 | inode_io_list_del |
| loading | R6 is ptr_inode invalid negative access: off=-8 | 1 | ovl_nlink_end |
| loading | R6 is ptr_key_vector invalid negative access: off=-32 | 1 | tnode_free |
| loading | R6 is ptr_kobject invalid negative access: off=-152 | 1 | blk_mq_hw_sysfs_release |
| loading | R6 is ptr_kthread_work invalid negative access: off=-264 | 1 | pwq_release_workfn |
| loading | R6 is ptr_list_head invalid negative access: off=-1224 | 1 | prepare_signal |
| loading | R6 is ptr_list_head invalid negative access: off=-152 | 1 | rescuer_thread |
| loading | R6 is ptr_list_head invalid negative access: off=-160 | 1 | reclaim_and_purge_vmap_areas |
| loading | R6 is ptr_list_head invalid negative access: off=-192 | 1 | unregister_netdevice_many_notify |
| loading | R6 is ptr_list_head invalid negative access: off=-280 | 1 | dev_map_notification |
| loading | R6 is ptr_list_head invalid negative access: off=-32 | 1 | css_set_move_task |
| loading | R6 is ptr_list_head invalid negative access: off=-4 | 1 | task_get_cgroup1 |
| loading | R6 is ptr_list_head invalid negative access: off=-48 | 1 | pools_show |
| loading | R6 is ptr_list_head invalid negative access: off=-56 | 1 | device_links_flush_sync_list |
| loading | R6 is ptr_list_head invalid negative access: off=-64 | 1 | timerfd_clock_was_set |
| loading | R6 is ptr_list_head invalid negative access: off=-664 | 1 | blk_mq_unquiesce_tagset |
| loading | R6 is ptr_list_head invalid negative access: off=-768 | 1 | blk_mq_update_nr_hw_queues |
| loading | R6 is ptr_list_head invalid negative access: off=-860 | 1 | __set_oom_adj |
| loading | R6 is ptr_list_head invalid negative access: off=-96 | 1 | acpi_ioapic_remove |
| loading | R6 is ptr_loop_cmd invalid negative access: off=-216 | 1 | lo_rw_aio_do_completion |
| loading | R6 is ptr_ns_common invalid negative access: off=-32 | 1 | ipcns_install |
| loading | R6 is ptr_ns_common invalid negative access: off=-56 | 1 | utsns_install |
| loading | R6 is ptr_ns_common invalid negative access: off=-88 | 1 | netns_install |
| loading | R6 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | __page_pool_alloc_netmems_slow |
| loading | R6 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | __splice_from_pipe |
| loading | R6 is ptr_scatterlist invalid variable offset: off=-32, var_off=(0x0; 0xfffffffe0) | 1 | skb_to_sgvec |
| loading | R6 is ptr_sem_array invalid variable offset: off=0, var_off=(0x38; 0x7fffc0) | 1 | do_smart_update |
| loading | R6 is ptr_signal_struct invalid variable offset: off=248, var_off=(0x0; 0xffffffff0) | 1 | get_cpu_itimer |
| loading | R6 is ptr_sk_msg invalid variable offset: off=44, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_trim |
| loading | R6 is ptr_task_struct invalid variable offset: off=0, var_off=(0x580; 0x78) | 1 | arm_timer |
| loading | R6 is ptr_task_struct invalid variable offset: off=2432, var_off=(0x0; 0x7fffffff8) | 1 | ptrace_set_debugreg |
| loading | R6 is ptr_timer_list invalid negative access: off=-120 | 1 | tcp_write_timer |
| loading | R6 is ptr_timer_list invalid negative access: off=-264 | 1 | serial8250_backup_timeout |
| loading | R6 is ptr_timer_list invalid negative access: off=-47 | 1 | est_timer |
| loading | R6 is ptr_timer_list invalid negative access: off=-56 | 1 | neigh_timer_handler |
| loading | R6 is ptr_timer_list invalid negative access: off=-584 | 1 | wake_oom_reaper |
| loading | R6 is ptr_timer_list invalid negative access: off=-624 | 1 | print_daily_error_info |
| loading | R6 is ptr_timer_list invalid negative access: off=-800 | 1 | tcp_keepalive_timer |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-16 | 1 | wake_page_function |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-8 | 1 | aio_poll_wake |
| loading | R6 is ptr_wake_q_node invalid negative access: off=-1784 | 1 | wake_up_q |
| loading | R6 is ptr_work_struct invalid negative access: off=-112 | 1 | virtnet_config_changed_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-1304 | 1 | update_super_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-280 | 1 | __cpu_map_entry_free |
| loading | R6 is ptr_work_struct invalid negative access: off=-328 | 1 | destroy_pid_namespace_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-336 | 1 | free_user_ns |
| loading | R6 is ptr_work_struct invalid negative access: off=-368 | 1 | sk_psock_destroy |
| loading | R6 is ptr_work_struct invalid negative access: off=-392 | 1 | wb_workfn |
| loading | R6 is ptr_work_struct invalid negative access: off=-48 | 1 | entry_release_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-856 | 1 | bpf_prog_free_deferred |
| loading | R6 is ptr_work_struct invalid negative access: off=-956 | 1 | module_section_image_free_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-96 | 1 | css_release_work_fn |
| loading | R6 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_add_exclusive |
| loading | R7 bitwise operator \|= on pointer prohibited | 1 | cp_dst_to_slots |
| loading | R7 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | intel_pmu_disable_event_ext |
| loading | R7 is ptr_bio invalid negative access: off=-36 | 1 | ioend_writeback_end_bio |
| loading | R7 is ptr_bpf_insn_aux_data invalid variable offset: off=0, var_off=(0x0; 0xfffffffff8) | 1 | update_loop_inline_state |
| loading | R7 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_fixup_kfunc_call |
| loading | R7 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | bpf_insn_array_init |
| loading | R7 is ptr_bpf_verifier_env invalid variable offset: off=4312, var_off=(0x0; 0x7fffffffff0) | 1 | grow_stack_state |
| loading | R7 is ptr_callback_head invalid negative access: off=-128 | 1 | put_cred_rcu |
| loading | R7 is ptr_callback_head invalid negative access: off=-312 | 1 | perf_pending_task |
| loading | R7 is ptr_callback_head invalid negative access: off=-648 | 1 | __sk_destruct |
| loading | R7 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | rt_cpu_seq_start |
| loading | R7 is ptr_device invalid negative access: off=-100 | 1 | pci_uevent |
| loading | R7 is ptr_device invalid negative access: off=-11 | 1 | virtio_dev_remove |
| loading | R7 is ptr_device invalid negative access: off=-152 | 1 | pci_acpi_setup |
| loading | R7 is ptr_device invalid negative access: off=-176 | 1 | printk_all_partitions |
| loading | R7 is ptr_device invalid negative access: off=-4 | 1 | quirk_intel_mch |
| loading | R7 is ptr_device_driver invalid negative access: off=-40 | 1 | platform_probe |
| loading | R7 is ptr_device_driver invalid negative access: off=-8 | 1 | acpi_device_remove |
| loading | R7 is ptr_device_driver invalid negative access: off=-96 | 1 | new_id_store |
| loading | R7 is ptr_elf64_shdr invalid variable offset: off=8, var_off=(0x0; 0x3fffffffc0) | 1 | module_section_image_alloc |
| loading | R7 is ptr_execmem_info invalid variable offset: off=44, var_off=(0x0; 0x3ffffffff0) | 1 | execmem_alloc |
| loading | R7 is ptr_fsnotify_mark invalid negative access: off=-8 | 1 | audit_mark_handle_event |
| loading | R7 is ptr_hlist_node invalid negative access: off=-104 | 1 | find_positive_dentry |
| loading | R7 is ptr_hlist_node invalid negative access: off=-152 | 1 | d_walk |
| loading | R7 is ptr_hlist_node invalid negative access: off=-32 | 1 | fsnotify_destroy_marks |
| loading | R7 is ptr_hlist_nulls_node invalid negative access: off=-54 | 1 | inet_twsk_purge |
| loading | R7 is ptr_hrtimer invalid negative access: off=-248 | 1 | hrtick |
| loading | R7 is ptr_hrtimer invalid negative access: off=-4 | 1 | dl_task_timer |
| loading | R7 is ptr_hrtimer invalid negative access: off=-84 | 1 | inactive_task_timer |
| loading | R7 is ptr_inet_ehash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __inet_check_established |
| loading | R7 is ptr_inode invalid negative access: off=-104 | 1 | shmem_evict_inode |
| loading | R7 is ptr_inode invalid negative access: off=-16 | 1 | proc_sys_evict_inode |
| loading | R7 is ptr_inode invalid negative access: off=-218 | 1 | ext4_find_extent |
| loading | R7 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_set_redirect |
| loading | R7 is ptr_inode invalid negative access: off=-52 | 1 | ext4_fc_write_inode_data |
| loading | R7 is ptr_inode invalid negative access: off=-640 | 1 | bdev_free_inode |
| loading | R7 is ptr_inode invalid negative access: off=-8 | 1 | ovl_verify_lowerdata |
| loading | R7 is ptr_inode invalid negative access: off=-88 | 1 | shmem_getattr |
| loading | R7 is ptr_inode invalid negative access: off=-96 | 1 | shmem_recalc_inode |
| loading | R7 is ptr_irq_work invalid negative access: off=-192 | 1 | perf_pending_disable |
| loading | R7 is ptr_irq_work invalid negative access: off=-24 | 1 | perf_pending_irq |
| loading | R7 is ptr_irq_work invalid negative access: off=-320 | 1 | rcu_iw_handler |
| loading | R7 is ptr_kobject invalid negative access: off=-320 | 1 | queue_attr_show |
| loading | R7 is ptr_kobject invalid negative access: off=-40 | 1 | pci_slot_release |
| loading | R7 is ptr_list_head invalid negative access: off=-1 | 1 | bio_set_pages_dirty |
| loading | R7 is ptr_list_head invalid negative access: off=-1016 | 1 | __linkwatch_run_queue |
| loading | R7 is ptr_list_head invalid negative access: off=-104 | 1 | rt_flush_dev |
| loading | R7 is ptr_list_head invalid negative access: off=-128 | 1 | perm_group_watchdog |
| loading | R7 is ptr_list_head invalid negative access: off=-136 | 1 | propagate_umount |
| loading | R7 is ptr_list_head invalid negative access: off=-168 | 1 | __disable_trace_kprobe |
| loading | R7 is ptr_list_head invalid negative access: off=-184 | 1 | cgroup_migrate_prepare_dst |
| loading | R7 is ptr_list_head invalid negative access: off=-200 | 1 | sync_bdevs |
| loading | R7 is ptr_list_head invalid negative access: off=-240 | 1 | loop_process_work |
| loading | R7 is ptr_list_head invalid negative access: off=-304 | 1 | perf_event_modify_attr |
| loading | R7 is ptr_list_head invalid negative access: off=-32 | 1 | gre_gro_receive |
| loading | R7 is ptr_list_head invalid negative access: off=-352 | 1 | dev_deactivate_many |
| loading | R7 is ptr_list_head invalid negative access: off=-4 | 1 | netdev_nl_napi_dump_one |
| loading | R7 is ptr_list_head invalid negative access: off=-40 | 1 | unregister_trigger |
| loading | R7 is ptr_list_head invalid negative access: off=-424 | 1 | blk_mq_alloc_sched_ctx_batch |
| loading | R7 is ptr_list_head invalid negative access: off=-472 | 1 | __perf_event_read_value |
| loading | R7 is ptr_list_head invalid negative access: off=-48 | 1 | kthreadd |
| loading | R7 is ptr_list_head invalid negative access: off=-64 | 1 | clockevents_suspend |
| loading | R7 is ptr_list_head invalid negative access: off=-76 | 1 | hvc_get_by_index |
| loading | R7 is ptr_llist_node invalid negative access: off=-40 | 1 | cleanup_net |
| loading | R7 is ptr_loop_cmd invalid negative access: off=-184 | 1 | lo_rw_aio |
| loading | R7 is ptr_napi_struct invalid negative access: off=-704 | 1 | virtnet_poll_tx |
| loading | R7 is ptr_net invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __unix_insert_socket |
| loading | R7 is ptr_net_device invalid variable offset: off=128, var_off=(0x0; 0x7fffffff8) | 1 | reset_xps_maps |
| loading | R7 is ptr_netdev_queue invalid variable offset: off=-80, var_off=(0x0; 0xffffffffc0) | 1 | netdev_unbind_all_sb_channels |
| loading | R7 is ptr_netlink_table invalid variable offset: off=180, var_off=(0x0; 0xfffff8) | 1 | __netlink_change_ngroups |
| loading | R7 is ptr_ns_common invalid negative access: off=-88 | 1 | sysfs_init_fs_context |
| loading | R7 is ptr_page invalid variable offset: off=0, var_off=(0x0; 0x3ffffc0) | 1 | bio_free_pages |
| loading | R7 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | splice_to_socket |
| loading | R7 is ptr_pnp_driver invalid negative access: off=-24 | 1 | card_remove_first |
| loading | R7 is ptr_range invalid variable offset: off=0, var_off=(0xf; 0x7fffffff0) | 1 | add_range_with_merge |
| loading | R7 is ptr_rb_node invalid negative access: off=-40 | 1 | __is_local_mountpoint |
| loading | R7 is ptr_rt_rq invalid negative access: off=-384 | 1 | enqueue_top_rt_rq |
| loading | R7 is ptr_sigqueue invalid negative access: off=-88 | 1 | posixtimer_sig_ignore |
| loading | R7 is ptr_sk_msg invalid variable offset: off=44, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_zerocopy_from_iter |
| loading | R7 is ptr_task_struct invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | __resched_curr |
| loading | R7 is ptr_timer_list invalid negative access: off=-56 | 1 | reqsk_timer_handler |
| loading | R7 is ptr_timer_list invalid negative access: off=-760 | 1 | tcp_delack_timer |
| loading | R7 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | get_total_entries_cpu |
| loading | R7 is ptr_ubuf_info invalid negative access: off=-16 | 1 | msg_zerocopy_complete |
| loading | R7 is ptr_work_struct invalid negative access: off=-120 | 1 | destroy_super_work |
| loading | R7 is ptr_work_struct invalid negative access: off=-152 | 1 | srcu_invoke_callbacks |
| loading | R7 is ptr_work_struct invalid negative access: off=-16 | 1 | bio_alloc_rescue |
| loading | R7 is ptr_work_struct invalid negative access: off=-256 | 1 | cgroup_finish_destroy_work_fn |
| loading | R7 is ptr_work_struct invalid negative access: off=-48 | 1 | aio_poll_complete_work |
| loading | R7 is ptr_work_struct invalid negative access: off=-488 | 1 | release_one_tty |
| loading | R7 pointer arithmetic on btf_func_or_null prohibited | 1 | tcp_rearm_rto |
| loading | R8 !read_ok | 1 | futex_unlock_pi |
| loading | R8 invalid mem access 'btf_func' | 1 | tcp_simple_retransmit |
| loading | R8 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | proc_get_long |
| loading | R8 is ptr_ invalid negative access: off=-8 | 1 | ext4_find_shared |
| loading | R8 is ptr_Qdisc invalid variable offset: off=512, var_off=(0x0; 0xffc0) | 1 | pfifo_fast_enqueue |
| loading | R8 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | __napi_build_skb |
| loading | R8 is ptr_acpi_walk_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | acpi_ds_obj_stack_pop_and_delete |
| loading | R8 is ptr_bio_vec invalid variable offset: off=-8, var_off=(0x0; 0xffff0) | 1 | bio_iov_iter_align_down |
| loading | R8 is ptr_bpf_tcp_iter_batch_item invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | bpf_iter_tcp_put_batch |
| loading | R8 is ptr_bpf_udp_iter_batch_item invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | bpf_iter_udp_put_batch |
| loading | R8 is ptr_btf_decl_tag_index invalid variable offset: off=8, var_off=(0x0; 0x7fffffff0) | 1 | btf_find_next_decl_tag |
| loading | R8 is ptr_btf_kfunc_set_tab invalid variable offset: off=368, var_off=(0x0; 0x7f8) | 1 | __btf_kfunc_is_allowed |
| loading | R8 is ptr_callback_head invalid negative access: off=-32 | 1 | rcu_sync_func |
| loading | R8 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __group_cpus_evenly |
| loading | R8 is ptr_ctl_table_set invalid negative access: off=-376 | 1 | net_ctl_set_ownership |
| loading | R8 is ptr_device invalid negative access: off=-376 | 1 | acpi_device_get_power |
| loading | R8 is ptr_device invalid negative access: off=-96 | 1 | acpi_processor_add |
| loading | R8 is ptr_device_driver invalid negative access: off=-88 | 1 | pci_device_probe |
| loading | R8 is ptr_elf64_shdr invalid variable offset: off=16, var_off=(0x0; 0x3fffffffc0) | 1 | apply_relocate_add |
| loading | R8 is ptr_ext4_group_info invalid variable offset: off=0, var_off=(0x0; 0x7fc) | 1 | ext4_mb_simple_scan_group |
| loading | R8 is ptr_fnhe_hash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | find_exception |
| loading | R8 is ptr_func_instance invalid variable offset: off=40, var_off=(0x0; 0x7fffffff8) | 1 | alloc_frame_masks |
| loading | R8 is ptr_hlist_node invalid negative access: off=-104 | 1 | simple_empty |
| loading | R8 is ptr_hlist_node invalid negative access: off=-136 | 1 | iterate_supers_type |
| loading | R8 is ptr_hlist_node invalid negative access: off=-152 | 1 | __do_SAK |
| loading | R8 is ptr_hlist_node invalid negative access: off=-20 | 1 | __vector_cleanup |
| loading | R8 is ptr_hlist_node invalid negative access: off=-312 | 1 | resend_irqs |
| loading | R8 is ptr_hrtimer invalid negative access: off=-176 | 1 | posix_timer_fn |
| loading | R8 is ptr_inet_hashinfo invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | raw_hash_sk |
| loading | R8 is ptr_inode invalid negative access: off=-218 | 1 | finish_range |
| loading | R8 is ptr_inode invalid negative access: off=-616 | 1 | bdev_alloc |
| loading | R8 is ptr_inode invalid negative access: off=-664 | 1 | blkdev_write_iter |
| loading | R8 is ptr_inode invalid negative access: off=-8 | 1 | proc_ns_instantiate |
| loading | R8 is ptr_irq_domain invalid variable offset: off=176, var_off=(0x0; 0x7fffffff8) | 1 | irq_domain_associate_locked |
| loading | R8 is ptr_irq_work invalid negative access: off=-8 | 1 | pid_list_refill_irq |
| loading | R8 is ptr_list_head invalid negative access: off=-1 | 1 | mlock_pte_range |
| loading | R8 is ptr_list_head invalid negative access: off=-1136 | 1 | exit_ptrace |
| loading | R8 is ptr_list_head invalid negative access: off=-1228 | 1 | complete_signal |
| loading | R8 is ptr_list_head invalid negative access: off=-144 | 1 | walk_process_tree |
| loading | R8 is ptr_list_head invalid negative access: off=-160 | 1 | vm_map_ram |
| loading | R8 is ptr_list_head invalid negative access: off=-216 | 1 | sync_inodes_sb |
| loading | R8 is ptr_list_head invalid negative access: off=-40 | 1 | netdev_nl_sock_priv_destroy |
| loading | R8 is ptr_list_head invalid negative access: off=-496 | 1 | perf_pmu_unregister |
| loading | R8 is ptr_list_head invalid negative access: off=-528 | 1 | bpf_get_kallsym |
| loading | R8 is ptr_list_head invalid negative access: off=-56 | 1 | blk_mq_dispatch_rq_list |
| loading | R8 is ptr_list_head invalid negative access: off=-560 | 1 | __wakeup_flusher_threads_bdi |
| loading | R8 is ptr_list_head invalid negative access: off=-64 | 1 | umount_tree |
| loading | R8 is ptr_list_head invalid negative access: off=-664 | 1 | blk_mq_quiesce_tagset |
| loading | R8 is ptr_list_head invalid negative access: off=-80 | 1 | check_for_nsfs_mounts |
| loading | R8 is ptr_list_head invalid negative access: off=-88 | 1 | __has_locked_children |
| loading | R8 is ptr_list_head invalid negative access: off=-96 | 1 | css_task_iter_advance |
| loading | R8 is ptr_mem_cgroup_per_node invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | lruvec_lru_size |
| loading | R8 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_set_tc_queue |
| loading | R8 is ptr_netdev_queue invalid variable offset: off=-80, var_off=(0x0; 0xffffffffc0) | 1 | netdev_unbind_sb_channel |
| loading | R8 is ptr_netdev_queue invalid variable offset: off=132, var_off=(0x0; 0xffffffffc0) | 1 | virtnet_tx_resume |
| loading | R8 is ptr_netdev_rx_queue invalid variable offset: off=144, var_off=(0x0; 0xffffffffc0) | 1 | netdev_nl_queue_fill_one |
| loading | R8 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | iter_file_splice_write |
| loading | R8 is ptr_pipe_buffer invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff8) | 1 | splice_folio_into_pipe |
| loading | R8 is ptr_poll_table_entry invalid negative access: off=-8 | 1 | poll_freewait |
| loading | R8 is ptr_range invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | clean_sort_range |
| loading | R8 is ptr_rb_node invalid negative access: off=-16 | 1 | insert_vmap_area |
| loading | R8 is ptr_rb_node invalid negative access: off=-24 | 1 | __kernfs_remove |
| loading | R8 is ptr_rb_node invalid negative access: off=-8 | 1 | bdi_get_by_id |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-392 | 1 | dl_rq_change_utilization |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-412 | 1 | task_non_contending |
| loading | R8 is ptr_scm_fp_list invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | __scm_destroy |
| loading | R8 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x100; 0x78) | 1 | set_process_cpu_timer |
| loading | R8 is ptr_timer_list invalid negative access: off=-16 | 1 | kthread_delayed_work_timer_fn |
| loading | R8 is ptr_upper_chunk invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | trace_pid_list_next |
| loading | R8 is ptr_work_struct invalid negative access: off=-120 | 1 | sk_psock_backlog |
| loading | R8 is ptr_work_struct invalid negative access: off=-424 | 1 | serial_8250_overrun_backoff_work |
| loading | R8 is ptr_work_struct invalid negative access: off=-52 | 1 | css_killed_work_fn |
| loading | R8 max value is outside of the allowed memory range | 1 | ident_p4d_init |
| loading | R8 pointer arithmetic on untrusted_btf_func prohibited | 1 | posix_cpu_timer_wait_running |
| loading | R9 invalid mem access 'btf_func' | 1 | tcp_write_queue_purge |
| loading | R9 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | bio_copy_data_iter |
| loading | R9 is ptr_bpf_insn_aux_data invalid variable offset: off=0, var_off=(0x0; 0xfc) | 1 | bpf_prune_dead_branches |
| loading | R9 is ptr_bpf_insn_aux_data invalid variable offset: off=100, var_off=(0x0; 0xfffffffff8) | 1 | compute_scc_callchain |
| loading | R9 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | try_match_pkt_pointers |
| loading | R9 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | cpuhp_kick_ap |
| loading | R9 is ptr_device invalid negative access: off=-152 | 1 | __resource_resize_store |
| loading | R9 is ptr_device invalid negative access: off=-24 | 1 | __pci_write_msi_msg |
| loading | R9 is ptr_device invalid negative access: off=-4 | 1 | pci_msi_update_mask |
| loading | R9 is ptr_dx_frame invalid negative access: off=-24 | 1 | dx_probe |
| loading | R9 is ptr_ext4_super_block invalid variable offset: off=0, var_off=(0x200; 0x7f) | 1 | ext4_sb_setparams |
| loading | R9 is ptr_gro_node invalid variable offset: off=16, var_off=(0x0; 0x18) | 1 | __gro_flush |
| loading | R9 is ptr_hlist_node invalid negative access: off=-104 | 1 | find_next_child |
| loading | R9 is ptr_hlist_node invalid negative access: off=-160 | 1 | d_find_alias |
| loading | R9 is ptr_hlist_node invalid negative access: off=-176 | 1 | d_mark_dontcache |
| loading | R9 is ptr_hlist_node invalid negative access: off=-32 | 1 | fsnotify_find_mark |
| loading | R9 is ptr_hlist_node invalid negative access: off=-98 | 1 | blk_mq_hctx_notify_offline |
| loading | R9 is ptr_inet_ehash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | inet_ehash_insert |
| loading | R9 is ptr_inode invalid negative access: off=-176 | 1 | ext4_ind_remove_space |
| loading | R9 is ptr_inode invalid negative access: off=-218 | 1 | ext4_ext_remove_space |
| loading | R9 is ptr_inode invalid negative access: off=-656 | 1 | trace_event_raw_event_writeback_single_inode_template |
| loading | R9 is ptr_irq_common_data invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | generic_handle_demux_domain_irq |
| loading | R9 is ptr_kobject invalid negative access: off=-200 | 1 | blk_mq_hw_sysfs_show |
| loading | R9 is ptr_list_head invalid negative access: off=-152 | 1 | propagate_mnt |
| loading | R9 is ptr_list_head invalid negative access: off=-256 | 1 | do_signal_stop |
| loading | R9 is ptr_list_head invalid negative access: off=-4 | 1 | proc_cgroup_show |
| loading | R9 is ptr_list_head invalid negative access: off=-880 | 1 | netdev_run_todo |
| loading | R9 is ptr_list_head invalid negative access: off=-96 | 1 | pci_ioapic_remove |
| loading | R9 is ptr_llist_node invalid negative access: off=-4 | 1 | sched_ttwu_pending |
| loading | R9 is ptr_netdev_queue invalid variable offset: off=132, var_off=(0x0; 0xffffffffc0) | 1 | virtnet_tx_pause |
| loading | R9 is ptr_rb_node invalid negative access: off=-24 | 1 | mount_too_revealing |
| loading | R9 is ptr_saved invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff0) | 1 | pick_link |
| loading | R9 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff0) | 1 | set_cpu_itimer |
| loading | R9 is ptr_sigqueue invalid negative access: off=-36 | 1 | posixtimer_deliver_signal |
| loading | R9 is ptr_sk_msg invalid variable offset: off=-32, var_off=(0x0; 0x1fffffffe0) | 1 | sk_psock_skb_ingress_enqueue |
| loading | R9 is ptr_timer_list invalid negative access: off=-144 | 1 | call_rcu_tasks_generic_timer |
| loading | R9 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_poll_remote |
| loading | R9 is ptr_trace_pid_list invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | trace_pid_list_set |
| loading | R9 is ptr_tracepoint_func invalid negative access: off=-8 | 1 | tracepoint_add_func |
| loading | R9 is ptr_udp_hslot invalid variable offset: off=0, var_off=(0x0; 0xffff0) | 1 | udp_lib_hash4 |
| loading | R9 is ptr_udp_hslot invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | udp_lib_unhash |
| loading | R9 is ptr_udp_hslot_main invalid variable offset: off=8, var_off=(0x0; 0x1fffe0) | 1 | udp_lib_rehash |
| loading | R9 is ptr_vfsmount invalid negative access: off=-16 | 1 | follow_up |
| loading | R9 is ptr_vring_desc_state_split invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | detach_buf_packed_in_order |
| loading | R9 is ptr_work_struct invalid negative access: off=-128 | 1 | css_free_rwork_fn |
| loading | R9 is ptr_work_struct invalid negative access: off=-696 | 1 | virtnet_rx_dim_work |
| loading | R9 pointer &= pointer prohibited | 1 | sock_map_update_common |
| loading | R9 pointer += pointer prohibited | 1 | kernfs_fop_release |
| loading | R9 pointer arithmetic with <<= operator prohibited | 1 | rb_alloc_aux |
| loading | R9 pointer arithmetic with >>= operator prohibited | 1 | __bpf_offload_dev_netdev_unregister |
| loading | access beyond struct block_device at off 968 size 4 | 1 | bdev_file_open_by_dev |
| loading | access beyond struct bpf_map at off 416 size 8 | 1 | arena_map_mmap |
| loading | access beyond struct bpf_map at off 516 size 4 | 1 | bpf_struct_ops_map_delete_elem |
| loading | access beyond struct cgroup_subsys_state at off 212 size 4 | 1 | mem_cgroup_private_id_get_online |
| loading | access beyond struct cgroup_subsys_state at off 416 size 8 | 1 | mem_cgroup_css_reset |
| loading | access beyond struct hlist_node at off 24 size 4 | 1 | bpf_iter_unix_batch |
| loading | access beyond struct list_head at off 1120 size 8 | 1 | netdev_rx_mode_work |
| loading | access beyond struct list_head at off 156 size 4 | 1 | mark_mounts_for_expiry |
| loading | access beyond struct list_head at off 16 size 8 | 1 | workqueue_init_topology |
| loading | access beyond struct list_head at off 1720 size 8 | 1 | call_netdevice_register_net_notifiers |
| loading | access beyond struct list_head at off 32 size 8 | 1 | acpi_turn_off_unused_power_resources |
| loading | access beyond struct list_head at off 840 size 4 | 1 | dev_getfirstbyhwtype |
| loading | access beyond struct list_head at off 984 size 4 | 1 | tcp_sk_exit_batch |
| loading | access beyond struct perf_event at off 2032 size 8 | 1 | bp_constraints_lock |
| loading | access beyond struct sbitmap_word at off 192 size 8 | 1 | sbitmap_resize |
| loading | access beyond struct sigqueue at off 80 size 4 | 1 | __sigqueue_free |
| loading | access beyond struct sk_buff at off 208 size 4 | 1 | kfree_skbmem |
| loading | access beyond struct sock at off 768 size 8 | 1 | netlink_overrun |
| loading | access beyond struct timer_list at off 40 size 4 | 1 | entropy_timer |
| loading | access beyond struct uart_port at off 604 size 4 | 1 | serial8250_start_tx |
| loading | access beyond struct work_struct at off 32 size 8 | 1 | flush_to_ldisc |
| loading | arg#0 pointer type STRUCT folio must point to scalar, or struct with scalar | 1 | ext4_dirty_journalled_data |
| loading | arg#0 pointer type STRUCT irq_data must point to scalar, or struct with scalar | 1 | hpet_clkevt_msi_resume |
| loading | arg#0 pointer type STRUCT ns_common must point to scalar, or struct with scalar | 1 | nsfs_evict |
| loading | arg#0 pointer type STRUCT prog_test_ref_kfunc must point to scalar, or struct with scalar | 1 | bpf_kfunc_call_test_release_dtor |
| loading | arg#0 reference type('UNKNOWN (anon)') candidate matching error: -22 | 1 | bpf_iter_init_seq_net |
| loading | arg#1 reference type('STRUCT console') is ambiguous | 1 | show_console_dev |
| loading | arg#1 reference type('STRUCT irq_info') is ambiguous | 1 | serial8250_interrupt |
| loading | arg#2 has pointer tag, but is not a pointer type | 1 | check_cand_cache |
| loading | arg#3 has pointer tag, but is not a pointer type | 1 | adjust_scalar_min_max_vals |
| loading | arg#5 has pointer tag, but is not a pointer type | 1 | arg_track_join |
| loading | cannot access ptr member pprev with moff 8 in struct hlist_node with off 8 size 4 | 1 | get_proc_net |
| loading | cannot access ptr member rb_left with moff 16 in struct rb_node with off 16 size 4 | 1 | kernfs_notify |
| loading | dereference of modified percpu_ptr_ ptr R1 off=256 disallowed | 1 | fixup_irqs |
| loading | dereference of modified percpu_ptr_ ptr R1 off=8 disallowed | 1 | lapic_online |
| loading | infinite loop detected at insn 13 | 1 | locks_dump_ctx_list |
| loading | infinite loop detected at insn 226 | 1 | show_all_workqueues |
| loading | infinite loop detected at insn 49 | 1 | seq_buf_do_printk |
| loading | infinite loop detected at insn 52 | 1 | setup_boot_kprobe_events |
| loading | infinite loop detected at insn 62 | 1 | tcp_recv_skb |
| loading | infinite loop detected at insn 74 | 1 | deferred_probe_timeout_work_func |
| loading | infinite loop detected at insn 93 | 1 | fprop_fraction_percpu |
| loading | invalid access to map value, value_size=7 off=7 size=1 | 1 | trace_event_raw_event_pcie_link_event |
| loading | invalid access to memory, mem_size=0 off=-40 size=8 | 1 | trigger_show |
| loading | invalid access to memory, mem_size=0 off=-400 size=8 | 1 | bpf_struct_ops_get |
| loading | invalid access to memory, mem_size=0 off=-56 size=8 | 1 | devres_free |
| loading | invalid access to memory, mem_size=0 off=-8 size=4 | 1 | bpf_ringbuf_commit |
| loading | invalid access to memory, mem_size=0 off=-88 size=4 | 1 | proto_seq_show |
| loading | invalid access to memory, mem_size=0 off=0 size=16 | 1 | bpf_cpumask_release_dtor |
| loading | invalid access to memory, mem_size=0 off=1 size=1 | 1 | ebpfos_kop_compiler_barrier_emit_x86 |
| loading | invalid access to memory, mem_size=0 off=1 size=4 | 1 | __arch_prepare_bpf_trampoline |
| loading | invalid access to memory, mem_size=0 off=16 size=8 | 1 | locks_show |
| loading | invalid access to memory, mem_size=0 off=32 size=8 | 1 | sock_hash_seq_next |
| loading | invalid access to memory, mem_size=0 off=4 size=1 | 1 | ebpfos_kop_cmp_mask_emit_x86 |
| loading | invalid access to memory, mem_size=0 off=4095 size=1 | 1 | path_mount |
| loading | invalid access to memory, mem_size=0 off=72 size=8 | 1 | trace_event_raw_event_console |
| loading | invalid access to memory, mem_size=1 off=-1 size=1 | 1 | repair_env_string |
| loading | invalid access to memory, mem_size=1 off=24 size=8 | 1 | wrmsr_unchecked_emit |
| loading | invalid access to memory, mem_size=1 off=5 size=1 | 1 | mac_address_string |
| loading | invalid access to memory, mem_size=1 off=5 size=8 | 1 | window_open_emit |
| loading | invalid access to memory, mem_size=1 off=511 size=1 | 1 | lookup_symbol_name |
| loading | invalid access to memory, mem_size=10 off=10 size=1 | 1 | acpi_ex_convert_to_object_type_string |
| loading | invalid access to memory, mem_size=112 off=112 size=8 | 1 | free_instance |
| loading | invalid access to memory, mem_size=112 off=192 size=8 | 1 | bpf_skb_copy |
| loading | invalid access to memory, mem_size=12 off=16 size=2 | 1 | ext4_cache_extents |
| loading | invalid access to memory, mem_size=12 off=16 size=8 | 1 | btf_enum64_show |
| loading | invalid access to memory, mem_size=12 off=20 size=4 | 1 | check_zero_holes |
| loading | invalid access to memory, mem_size=128 off=142 size=1 | 1 | fib_nh_match |
| loading | invalid access to memory, mem_size=128 off=492 size=2 | 1 | netlink_autobind |
| loading | invalid access to memory, mem_size=128 off=704 size=8 | 1 | kernel_accept |
| loading | invalid access to memory, mem_size=13 off=24 size=8 | 1 | acpi_ev_pci_config_region_setup |
| loading | invalid access to memory, mem_size=144 off=-64 size=8 | 1 | mod_lruvec_state |
| loading | invalid access to memory, mem_size=144 off=208 size=8 | 1 | shm_try_destroy_orphaned |
| loading | invalid access to memory, mem_size=15 off=32 size=8 | 1 | acpi_ev_notify_dispatch |
| loading | invalid access to memory, mem_size=152 off=152 size=8 | 1 | platform_match |
| loading | invalid access to memory, mem_size=157 off=320 size=8 | 1 | arp_seq_show |
| loading | invalid access to memory, mem_size=16 off=-2 size=1 | 1 | ip_options_undo |
| loading | invalid access to memory, mem_size=16 off=-8 size=8 | 1 | node_pull_suffix |
| loading | invalid access to memory, mem_size=16 off=0 size=4088 | 1 | bpf_iter_bits_new |
| loading | invalid access to memory, mem_size=16 off=32 size=2 | 1 | rtnl_calcit |
| loading | invalid access to memory, mem_size=16 off=32 size=8 | 1 | intel_pmu_lbr_restore |
| loading | invalid access to memory, mem_size=16 off=620 size=4 | 1 | perf_event_groups_first |
| loading | invalid access to memory, mem_size=160 off=160 size=1 | 1 | ext4_inode_csum |
| loading | invalid access to memory, mem_size=160 off=160 size=8 | 1 | workqueue_sysfs_register |
| loading | invalid access to memory, mem_size=168 off=168 size=8 | 1 | rethook_trampoline_handler |
| loading | invalid access to memory, mem_size=168 off=176 size=8 | 1 | sysvipc_msg_proc_show |
| loading | invalid access to memory, mem_size=176 off=176 size=8 | 1 | sysvipc_shm_proc_show |
| loading | invalid access to memory, mem_size=176 off=224 size=8 | 1 | probes_profile_seq_show |
| loading | invalid access to memory, mem_size=19 off=27 size=8 | 1 | pnpacpi_parse_allocated_vendor |
| loading | invalid access to memory, mem_size=2 off=3 size=1 | 1 | perf_tp_event |
| loading | invalid access to memory, mem_size=2 off=4 size=4 | 1 | __inet_bind |
| loading | invalid access to memory, mem_size=2 off=5 size=1 | 1 | __static_call_validate |
| loading | invalid access to memory, mem_size=2 off=56 size=8 | 1 | ptype_seq_next |
| loading | invalid access to memory, mem_size=20 off=20 size=1 | 1 | tcp_parse_mss_option |
| loading | invalid access to memory, mem_size=200 off=208 size=8 | 1 | inet_csk_route_child_sock |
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
| loading | invalid access to memory, mem_size=2387 off=2387 size=1 | 1 | acpi_ut_match_predefined_method |
| loading | invalid access to memory, mem_size=24 off=24 size=1 | 1 | ovl_get_index_name_fh |
| loading | invalid access to memory, mem_size=24 off=32 size=8 | 1 | acpi_eval_osc |
| loading | invalid access to memory, mem_size=24 off=48 size=4 | 1 | vfs_dedupe_file_range |
| loading | invalid access to memory, mem_size=256 off=-108 size=4 | 1 | remove_entity_load_avg |
| loading | invalid access to memory, mem_size=256 off=256 size=1 | 1 | reserve_mem_find_by_name_nolock |
| loading | invalid access to memory, mem_size=256 off=256 size=4 | 1 | hpet_clkevt_set_state_periodic |
| loading | invalid access to memory, mem_size=256 off=256 size=8 | 1 | __mem_cgroup_uncharge_folios |
| loading | invalid access to memory, mem_size=256 off=280 size=8 | 1 | count_semcnt |
| loading | invalid access to memory, mem_size=304 off=304 size=1 | 1 | pnp_fixup_device |
| loading | invalid access to memory, mem_size=312 off=312 size=8 | 1 | invoke_bpf |
| loading | invalid access to memory, mem_size=3136 off=3332 size=4 | 1 | univ8250_console_match |
| loading | invalid access to memory, mem_size=3136 off=3432 size=4 | 1 | serial8250_register_ports |
| loading | invalid access to memory, mem_size=3136 off=3480 size=8 | 1 | serial8250_remove |
| loading | invalid access to memory, mem_size=32 off=200 size=8 | 1 | mnt_may_suid |
| loading | invalid access to memory, mem_size=320 off=376 size=8 | 1 | sysvipc_sem_proc_show |
| loading | invalid access to memory, mem_size=328 off=328 size=4 | 1 | arp_solicit |
| loading | invalid access to memory, mem_size=336 off=336 size=1 | 1 | identify_cpu |
| loading | invalid access to memory, mem_size=336 off=336 size=4 | 1 | array_map_mem_usage |
| loading | invalid access to memory, mem_size=336 off=352 size=4 | 1 | stack_map_mem_usage |
| loading | invalid access to memory, mem_size=336 off=360 size=8 | 1 | sock_map_link |
| loading | invalid access to memory, mem_size=336 off=372 size=4 | 1 | dev_map_mem_usage |
| loading | invalid access to memory, mem_size=336 off=400 size=4 | 1 | operations_memory |
| loading | invalid access to memory, mem_size=336 off=440 size=8 | 1 | trie_mem_usage |
| loading | invalid access to memory, mem_size=336 off=824 size=4 | 1 | htab_map_mem_usage |
| loading | invalid access to memory, mem_size=352 off=352 size=1 | 1 | ethtool_str_to_medium |
| loading | invalid access to memory, mem_size=36 off=36 size=1 | 1 | acpi_ut_verify_checksum |
| loading | invalid access to memory, mem_size=4 off=16 size=8 | 1 | __wrmsr_on_cpu |
| loading | invalid access to memory, mem_size=4 off=4 size=2 | 1 | fib_gw_from_via |
| loading | invalid access to memory, mem_size=4 off=8 size=1 | 1 | rtnl_validate_mdb_entry_del_bulk |
| loading | invalid access to memory, mem_size=4 off=8 size=4 | 1 | ring_buffer_event_data |
| loading | invalid access to memory, mem_size=4 off=8 size=8 | 1 | devm_irq_match |
| loading | invalid access to memory, mem_size=40 off=40 size=1 | 1 | linked_regs_pack |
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
| loading | invalid access to memory, mem_size=536 off=-16 size=8 | 1 | ovl_inode_version_get |
| loading | invalid access to memory, mem_size=536 off=-160 size=8 | 1 | ext4_inode_is_fast_symlink |
| loading | invalid access to memory, mem_size=536 off=-224 size=4 | 1 | ext4_get_branch |
| loading | invalid access to memory, mem_size=536 off=-40 size=8 | 1 | ext4_update_inode_size |
| loading | invalid access to memory, mem_size=536 off=-48 size=8 | 1 | proc_lookup |
| loading | invalid access to memory, mem_size=536 off=-648 size=8 | 1 | blkdev_iomap_begin |
| loading | invalid access to memory, mem_size=536 off=536 size=8 | 1 | ext4_block_zero_eof |
| loading | invalid access to memory, mem_size=536 off=616 size=8 | 1 | ext4_es_cache_extent |
| loading | invalid access to memory, mem_size=536 off=672 size=8 | 1 | ext4_da_get_block_prep |
| loading | invalid access to memory, mem_size=536 off=688 size=8 | 1 | __remove_pending |
| loading | invalid access to memory, mem_size=536 off=764 size=4 | 1 | ext4_set_iomap |
| loading | invalid access to memory, mem_size=536 off=772 size=4 | 1 | ext4_get_projid |
| loading | invalid access to memory, mem_size=576 off=728 size=8 | 1 | unix_seq_show |
| loading | invalid access to memory, mem_size=6 off=-8 size=8 | 1 | fib_trie_seq_show |
| loading | invalid access to memory, mem_size=64 off=104 size=4 | 1 | vp_active_vq |
| loading | invalid access to memory, mem_size=64 off=248 size=8 | 1 | blk_mq_alloc_request_hctx |
| loading | invalid access to memory, mem_size=64 off=64 size=4 | 1 | pcpu_dump_alloc_info |
| loading | invalid access to memory, mem_size=64 off=96 size=8 | 1 | dev_uevent_filter |
| loading | invalid access to memory, mem_size=728 off=1116 size=4 | 1 | tcp_delack_max |
| loading | invalid access to memory, mem_size=728 off=1136 size=8 | 1 | tcp_tso_segs |
| loading | invalid access to memory, mem_size=728 off=1144 size=8 | 1 | tcp_mtu_to_mss |
| loading | invalid access to memory, mem_size=728 off=1336 size=4 | 1 | tcp_get_info |
| loading | invalid access to memory, mem_size=728 off=1368 size=4 | 1 | tcp_current_mss |
| loading | invalid access to memory, mem_size=728 off=1390 size=1 | 1 | tcp_openreq_init_rwin |
| loading | invalid access to memory, mem_size=728 off=2196 size=4 | 1 | tcp_set_keepalive |
| loading | invalid access to memory, mem_size=728 off=736 size=4 | 1 | tcp_get_metrics |
| loading | invalid access to memory, mem_size=728 off=740 size=2 | 1 | ip_build_and_send_pkt |
| loading | invalid access to memory, mem_size=728 off=744 size=8 | 1 | inet_csk_rebuild_route |
| loading | invalid access to memory, mem_size=728 off=760 size=8 | 1 | netlink_sock_destruct |
| loading | invalid access to memory, mem_size=728 off=761 size=1 | 1 | udp_unicast_rcv_skb |
| loading | invalid access to memory, mem_size=728 off=776 size=4 | 1 | inet_sk_get_local_port_range |
| loading | invalid access to memory, mem_size=728 off=952 size=4 | 1 | unix_inq_len |
| loading | invalid access to memory, mem_size=8 off=-8 size=8 | 1 | argv_free |
| loading | invalid access to memory, mem_size=8 off=1 size=8 | 1 | __bitmap_shift_left |
| loading | invalid access to memory, mem_size=8 off=12 size=4 | 1 | print_bpf_insn |
| loading | invalid access to memory, mem_size=8 off=248 size=8 | 1 | rtnl_create_link |
| loading | invalid access to memory, mem_size=8 off=4 size=8 | 1 | acpi_parse_lapic_addr_ovr |
| loading | invalid access to memory, mem_size=8 off=40 size=8 | 1 | __nh_valid_dump_req |
| loading | invalid access to memory, mem_size=8 off=8 size=2 | 1 | acpi_parse_int_src_ovr |
| loading | invalid access to memory, mem_size=80 off=104 size=8 | 1 | bpf_tracing_link_show_fdinfo |
| loading | invalid access to memory, mem_size=80 off=80 size=4 | 1 | irq_create_of_mapping |
| loading | invalid access to memory, mem_size=8192 off=8196 size=1 | 1 | find_isa_irq_pin |
| loading | invalid access to memory, mem_size=8224 off=8224 size=1 | 1 | acpi_pnp_match |
| loading | invalid access to memory, mem_size=848 off=-8 size=4 | 1 | m_show |
| loading | invalid access to memory, mem_size=88 off=88 size=8 | 1 | show_map |
| loading | invalid access to memory, mem_size=9 off=16 size=8 | 1 | acpi_get_parent |
| loading | invalid access to memory, mem_size=9 off=32 size=8 | 1 | acpi_get_next_object |
| loading | invalid access to memory, mem_size=9216 off=9233 size=1 | 1 | find_isa_irq_apic |
| loading | invalid access to memory, mem_size=94 off=112 size=8 | 1 | vring_interrupt |
| loading | invalid access to memory, mem_size=96 off=1008 size=8 | 1 | bpf_prog_mark_insn_arrays_ready |
| loading | invalid access to memory, mem_size=96 off=96 size=8 | 1 | bpf_prog_calc_tag |
| loading | invalid func unknown#1144 | 1 | amd_get_event_constraints_f15h |
| loading | invalid func unknown#1168 | 1 | __pi___startup_64 |
| loading | invalid func unknown#1248 | 1 | memremap |
| loading | invalid func unknown#1320 | 1 | ret_from_fork |
| loading | invalid func unknown#1760 | 1 | do_syscall_64 |
| loading | invalid func unknown#1952 | 1 | stop_machine_cpuslocked |
| loading | invalid func unknown#2136 | 1 | blk_mq_end_request_batch |
| loading | invalid func unknown#2312 | 1 | tcp_zerocopy_receive |
| loading | invalid func unknown#2976 | 1 | elf_load |
| loading | invalid func unknown#3216 | 1 | change_protection |
| loading | invalid func unknown#3264 | 1 | generic_map_delete_batch |
| loading | invalid func unknown#3440 | 1 | netlink_getsockopt |
| loading | invalid func unknown#3736 | 1 | generic_map_update_batch |
| loading | invalid func unknown#4056 | 1 | exit_robust_list |
| loading | invalid func unknown#4192 | 1 | copy_fid_info_to_user |
| loading | invalid func unknown#4288 | 1 | genl_register_family |
| loading | invalid func unknown#5208 | 1 | ptrace_request |
| loading | invalid func unknown#584 | 1 | __pi_startup_64_setup_gdt_idt |
| loading | invalid func unknown#616 | 1 | __x64_sys_io_cancel |
| loading | invalid func unknown#6464 | 1 | ethtool_rxnfc_copy_to_user |
| loading | invalid read from stack R1 off=-53 size=255 | 1 | smp_text_poke_quiescent_transaction |
| loading | invalid read from stack R1 off=0 size=8 | 1 | __filemap_fdatawait_range |
| loading | invalid read from stack R2 off=0 size=4 | 1 | btf_parse_fields |
| loading | invalid read from stack R2 off=0 size=8 | 1 | mapping_try_invalidate |
| loading | invalid read from stack R3 off=0 size=1 | 1 | record_print_text |
| loading | invalid read from stack R4 off=0 size=1 | 1 | proc_put_long |
| loading | invalid read from stack R5 off=0 size=1 | 1 | x86_pmu_add |
| loading | invalid read from stack R6 off=0 size=1 | 1 | console_setup |
| loading | invalid read from stack R6 off=72 size=8 | 1 | bus_sort_breadthfirst |
| loading | invalid read from stack R9 off=8 size=4 | 1 | init_memory_mapping |
| loading | invalid size of register fill | 1 | check_reg_type_with_state |
| loading | invalid unbounded variable-offset read from stack R12 | 1 | pbus_size_mem |
| loading | invalid unbounded variable-offset read from stack R3 | 1 | ext4_ind_map_blocks |
| loading | invalid unbounded variable-offset write to stack R3 | 1 | alloc_pid |
| loading | invalid variable-offset read from stack R3 var_off=(0x0; 0xfffffffffffffff8) off=0 size=8 | 1 | udp_lib_get_port |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffff8) off=0 size=8 | 1 | acpi_ds_create_operands |
| loading | invalid write to stack R0 off=0 size=4 | 1 | irq_domain_xlate_twocell |
| loading | invalid write to stack R2 off=0 size=8 | 1 | aa_pivotroot |
| loading | invalid write to stack R4 off=0 size=1 | 1 | sock_sendmsg |
| loading | invalid write to stack R5 off=7 size=1 | 1 | netdev_nl_page_pool_get_doit |
| loading | invalid write to stack R6 off=0 size=4 | 1 | irq_domain_xlate_twothreecell |
| loading | math between mem_or_null pointer and 2147483648 is not allowed | 1 | pgd_free |
| loading | math between mem_or_null pointer and 2305843009213693951 is not allowed | 1 | rcu_barrier_handler |
| loading | math between percpu_mem pointer and -2109382656 is not allowed | 1 | free_percpu |
| loading | math between rdonly_mem pointer and 2147483648 is not allowed | 1 | early_ioremap_init |
| loading | math between trusted_ptr_ pointer and 2147483648 is not allowed | 1 | arch_setup_zero_pages |
| loading | math between untrusted_ptr_ pointer and 4294967263 is not allowed | 1 | insn_get_addr_ref |
| loading | math between untrusted_ptr_or_null_ pointer and -549755813764 is not allowed | 1 | __rmqueue_pcplist |
| loading | mem pointer offset -4294967295 is not allowed | 1 | bio_free |
| loading | misaligned access off (0x0; 0x7fffffff)+0 size 4 | 1 | __bpf_obj_drop_impl |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+1152 size 4 | 1 | exit_shm |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+128 size 4 | 1 | vms_gather_munmap_vmas |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+176 size 8 | 1 | bpf_map_get_curr_or_next |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+20 size 4 | 1 | buffer_pipe_buf_get |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+2048 size 8 | 1 | netdev_genl_netdevice_event |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+32 size 8 | 1 | kernfs_fop_mmap |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+368 size 8 | 1 | free_irq |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+40 size 4 | 1 | anon_vma_fork |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+40 size 8 | 1 | __kthread_create_on_node |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+448 size 4 | 1 | create_new_namespaces |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+60 size 4 | 1 | fib_notify |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+64 size 8 | 1 | irq_thread_dtor |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+76 size 4 | 1 | eventfs_create_events_dir |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+8 size 4 | 1 | skb_zerocopy_clone |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_destroy | 1 | kmem_cache_iter_seq_stop |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_next | 1 | kmem_cache_iter_seq_next |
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
| loading | recursive call from __pci_bus_size_bridges() to __pci_bus_size_bridges() | 1 | __pci_bus_size_bridges |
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
| loading | recursive call from cell_layout.12830() to cell_layout.12830() | 1 | bpf_operations_update |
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
| loading | recursive call from netif_disable_lro() to netif_disable_lro() | 1 | netif_disable_lro |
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
| loading | sleepable global function aa_simple_write_to_buffer() called in non-sleepable prog | 1 | profile_remove |
| loading | sleepable global function copy_clone_args_from_user() called in non-sleepable prog | 1 | __x64_sys_clone3 |
| loading | sleepable global function do_semtimedop() called in non-sleepable prog | 1 | __x64_sys_semop |
| loading | sleepable global function ioctl_preallocate() called in non-sleepable prog | 1 | file_ioctl |
| loading | sleepable global function perf_copy_attr() called in non-sleepable prog | 1 | __x64_sys_perf_event_open |
| loading | sleepable global function wants_mount_setattr() called in non-sleepable prog | 1 | __x64_sys_mount_setattr |
| loading | untrusted_ptr_ pointer offset -9223372036854775808 is not allowed | 1 | __tlb_remove_page_size |
| loading | value -103079215104 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | ext4_ext_rm_idx |
| loading | value -103079215104 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | drop_links |
| loading | value -120259084288 makes trusted_ptr_ pointer be out of bounds | 1 | dev_fill_forward_path |
| loading | value -12884901888 makes trusted_ptr_ pointer be out of bounds | 1 | __collect_linked_regs |
| loading | value -154618822656 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | module_get_offset_and_type |
| loading | value -17179869184 makes percpu_ptr_ pointer be out of bounds | 1 | arena_free_pages |
| loading | value -206158430208 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | init_srcu_struct_nodes |
| loading | value -2147483648 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | ext4_attr_store |
| loading | value -257698037760 makes trusted_ptr_ pointer be out of bounds | 1 | audit_alloc_name |
| loading | value -257698037760 makes untrusted_ptr_ pointer be out of bounds | 1 | check_ptr_to_map_access |
| loading | value -2662879723520 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | virtnet_disable_queue_pair |
| loading | value -3298534883328 makes percpu_ptr_ pointer be out of bounds | 1 | bpf_try_get_buffers |
| loading | value -412316860320 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | net_rx_queue_update_kobjects |
| loading | value -412316860416 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | netdev_queue_update_kobjects |
| loading | value -4294967295 makes untrusted_ptr_ pointer be out of bounds | 1 | rb_update_meta_page |
| loading | value -498216206336 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | __netlink_seq_next |
| loading | value -51539607536 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | memblock_setclr_flag |
| loading | value -51539607552 makes ptr_ pointer be out of bounds | 1 | intel_guest_get_msrs |
| loading | value -51539607552 makes ptr_or_null_ pointer be out of bounds | 1 | smp_text_poke_batch_add |
| loading | value -85899345920 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | mem_cgroup_update_lru_size |
| loading | value -9223372036854775807 makes map_value pointer be out of bounds | 1 | strncasecmp |
| loading | variable percpu_ptr_ access var_off=(0x0; 0x7fffffff8) disallowed | 1 | do_try_to_free_pages |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| compilation | missing_current_compile_receipt | 170 | __begin_current_label_crit_section.23388; __do_trace_consume_skb.31448; __do_trace_contention_begin.12417 |

Result: verified.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.
