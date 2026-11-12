# Kernel measurement

Path: build. Stage: verification.

Scope: Retained normal BPF_PROG_LOAD results; accepted definitions only. Failed/incomplete loads retain unknown execution/native status; no boot or live claim.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-verification-20261112T234712Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 29422 |
| compiled | 29422 |
| running_ebpf_from_boot | unknown |
| verified | 10308 |
| live_replaceable | unknown |
| native | unknown |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 8197 | 75 | program of this type cannot use helper bpf_unspec#0 | amd_pmu_check_overflow; page_fault_oops; __ioremap_caller |
| pointer_provenance | 5532 | 157 | R1 invalid mem access 'scalar' | phys_p4d_init; kernel_ident_mapping_free; emit_indirect_jump_ctx |
| memory_bounds | 2352 | 971 | access beyond struct tracepoint_func at off 24 size 8 | phys_pud_init; flush_sigqueue_mask; rcu_free_wq |
| memory_write_authority | 574 | 19 | R1 cannot write into rdonly_untrusted_mem | default_affinity_write; timer_list_start; cgroup_show_options |
| loop_bound | 465 | 92 | infinite loop detected at insn 10 | __balance_callbacks; __nbcon_context_update_unsafe; irq_finalize_oneshot |
| offset_bounds | 435 | 203 | value -2147483648 makes mem pointer be out of bounds | _cpu_up; add_range_with_merge; dec_ucount |
| program_context | 248 | 37 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 208 | 108 | recursive call from __nla_validate_parse() to __nla_validate_parse() | native_scalar_record_arg; check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id |
| verifier_limit | 175 | 2 | The sequence of 65537 jumps is too complex. | __find_nth_and_bit; _parse_integer_limit; cred_fscmp |
| register_initialization | 144 | 7 | R3 !read_ok | panic; _printk_deferred; _printk |
| ownership | 39 | 2 | R1 must be referenced or trusted | prb_read_valid; bpf_task_work_ctx_reset; fwnode_get_named_child_node_count |
| btf_prototype | 34 | 16 | arg#0 expected pointer to stack or const struct bpf_dynptr | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| btf_metadata | 33 | 16 | struct ctl_table doesn't have field at offset 22 | vp_notify_with_data; virtqueue_enable_cb_prepare_packed; ptrace_setsiginfo |
| stack | 27 | 11 | invalid size of register spill | proc_task_name; perf_event_ksymbol; devt_from_devname |
| pointer_member_access | 24 | 19 | cannot access ptr member match with moff 264 in struct regex with off 264 size 1 | regex_match_full; acquire_reference_state; acpi_remove_gpe_handler |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |

Recorded entries by tier: trusted 18489 unknown 625 verified 10308.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | program of this type cannot use helper bpf_unspec#0 | 8036 | BUG_func; __UNIQUE_ID_ati_force_enable_hpet_389; __UNIQUE_ID_sb600_disable_hpet_bar_518 |
| loading | R1 invalid mem access 'scalar' | 1047 | __UNIQUE_ID_rs690_fix_64bit_dma_570; __blk_mq_issue_directly; __blk_rq_map_sg |
| loading | R2 invalid mem access 'scalar' | 388 | __acpi_osi_setup_darwin; __blk_mq_sched_dispatch_requests; __bpf_link_seq_show |
| loading | R0 invalid mem access 'scalar' | 281 | __bpf_list_del; __bpf_sk_lookup; __devm_add_action |
| loading | R6 invalid mem access 'scalar' | 281 | __alloc; __alloc_disk_node; __bpf_offload_dev_netdev_register |
| loading | R1 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 272 | __blkdev_issue_zero_pages; __cgroup1_procs_write; __d_unalias |
| loading | R7 invalid mem access 'scalar' | 252 | __bpf_lru_list_shrink; __component_add; __kernfs_iattrs |
| loading | R3 invalid mem access 'scalar' | 250 | ___p4d_free_tlb; ___pmd_free_tlb; ___pud_free_tlb |
| loading | access beyond struct tracepoint_func at off 24 size 8 | 246 | __traceiter_alarmtimer_fired; __traceiter_alarmtimer_start; __traceiter_alloc_vmap_area |
| loading | R8 invalid mem access 'scalar' | 197 | __bpf_async_init; __build_skb; __devm_irq_alloc_descs |
| loading | R2 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 156 | __bpf_prog_put_noref; __dev_remove_pack; __do_fault |
| loading | R0 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 146 | __dl_server_attach_root; __initstub__kmod_blk_mq__735_5333_blk_mq_init4; __initstub__kmod_core__547_8606_fixup_ht_bug4 |
| loading | R1 cannot write into rdonly_untrusted_mem | 135 | __iptunnel_pull_header; __locks_delete_block; __remove_inode_hash |
| loading | R4 invalid mem access 'scalar' | 125 | __acpi_match_device; __bitmap_shift_right; __ext4_check_dir_entry |
| loading | R9 invalid mem access 'scalar' | 123 | __alloc_skb; __bh_read_batch; __detach_mounts |
| loading | program must be sleepable to call sleepable kfunc _copy_from_user | 123 | ____sys_sendmsg; __copy_msghdr; __copy_siginfo_from_user |
| loading | The sequence of 65537 jumps is too complex. | 119 | __bitmap_equal; __bitmap_intersects; __bitmap_or_equal |
| loading | R1 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 99 | __d_lookup_rcu_op_compare; __initstub__kmod_bpf_trace__885_2228_send_signal_irq_work_init4; __initstub__kmod_locks__615_3097_filelock_init1 |
| loading | R1 invalid mem access 'untrusted_ptr_or_null_' | 95 | __bpf_free_used_maps; __folio_lock_or_retry; __inet_del_ifa |
| loading | R1 cannot write into rdonly_mem | 89 | __apic_intr_mode_select; __initstub__kmod_cacheinfo__343_820_cache_ap_registerearly; __initstub__kmod_tcp_bpf__878_660_tcp_bpf_v4_build_proto7 |
| loading | R5 invalid mem access 'scalar' | 89 | __absent_pages_in_range; __netif_get_rx_queue_lease; __pcie_print_link_status |
| loading | R2 cannot write into rdonly_untrusted_mem | 83 | __blk_mq_alloc_map_and_rqs; __bpf_skb_meta_store_bytes; __netdev_name_node_alt_destroy |
| loading | R3 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 82 | __blk_mq_get_tag; __clear_task_blocked_on; __do_wait |
| loading | R1 pointer arithmetic on mem_or_null prohibited, null-check it first | 77 | __apply_relocation; __bitmap_clear; __bitmap_set |
| loading | R1 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 73 | __gup_longterm_locked; __hw_addr_list_reconcile; __irq_do_set_handler |
| loading | math between untrusted_ptr_ pointer and register with unbounded min value is not allowed | 67 | ___kmalloc_large_node; __p4d_alloc; __pci_ioremap_resource |
| loading | recursive call from __nla_validate_parse() to __nla_validate_parse() | 58 | __nla_parse; __nla_validate; __nla_validate_parse |
| loading | BPF program is too large. Processed 32000001 insn | 56 | __bitmap_and; __bitmap_andnot; __bitmap_complement |
| loading | R3 !read_ok | 56 | SEQ_printf; __btf_verifier_log; __request_module |
| loading | R6 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 55 | __dequeue_entity; __free_one_page; __hw_addr_add_ex |
| loading | R8 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 55 | __inet_csk_reqsk_queue_drop; __intel_shared_reg_get_constraints; __kill_pgrp_info |
| loading | R7 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 53 | ___d_drop; __blk_mq_alloc_driver_tag; __blk_mq_tag_busy |
| loading | math between trusted_ptr_ pointer and register with unbounded min value is not allowed | 53 | IO_APIC_get_PCI_irq_vector; ___free_pages; __isolate_free_page |
| loading | access beyond struct trace_entry at off 12 size 4 | 50 | trace_raw_output_cpu; trace_raw_output_cpu_frequency_limits; trace_raw_output_cpuhp_enter |
| loading | invalid access to memory, mem_size=1 off=1 size=1 | 48 | __acpi_device_modalias; __mincore_unmapped_range; acpi_ex_convert_to_ascii |
| loading | R3 cannot write into rdonly_untrusted_mem | 46 | __bpf_skb_change_head; __bpf_skb_store_bytes; __ip_select_ident |
| loading | access beyond struct trace_entry at off 8 size 4 | 46 | trace_raw_output_blkdev_zone_mgmt; trace_raw_output_block_bio; trace_raw_output_block_split |
| loading | R6 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 45 | __disk_unblock_events; __migrate_task; __send_signal_locked |
| loading | R5 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 42 | __netif_mp_open_rxq; acpi_hw_clear_gpe_block; acpi_hw_disable_gpe_block |
| loading | R6 cannot write into rdonly_untrusted_mem | 42 | __iomap_dio_bio_end_io; __kfifo_dma_in_finish_r; __process_echoes |
| loading | R0 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 41 | __sk_msg_recvmsg; acpi_ev_get_gpe_event_info; acpi_ev_low_get_gpe_info |
| loading | sleepable global function do_getname() called in non-sleepable prog | 40 | __x64_sys_chdir; __x64_sys_chroot; __x64_sys_execve |
| loading | access beyond struct trace_entry at off 8 size 8 | 39 | trace_raw_output_alarm_class; trace_raw_output_cap_capable; trace_raw_output_ctime_ns_xchg |
| loading | R1 must be referenced or trusted | 38 | __console_rewind_all; acpi_fwnode_get_named_child_node; acpi_graph_get_child_prop_value |
| loading | R9 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 38 | __inet_check_established; __ww_mutex_die; bd_prepare_to_claim |
| loading | access beyond struct trace_entry at off 16 size 8 | 38 | trace_raw_output_block_buffer; trace_raw_output_block_rq; trace_raw_output_consume_skb |
| loading | R4 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | 37 | __store_entry_arg; __tty_insert_flip_string_flags; adjust_btf_func |
| loading | R7 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 36 | __check_reg_arg; __device_set_driver_override; __do_SAK |
| loading | R5 invalid mem access 'mem_or_null' | 35 | base64_encode; bpf_jit_fill_hole_with_zero; devinet_conf_proc |
| loading | R2 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 33 | __hw_addr_del_entry; blk_mq_rq_ctx_init; bpf_mark_chain_precision |
| loading | access beyond struct list_head at off 16 size 8 | 32 | __acpi_pci_root_release_info; __blk_flush_plug; __fw_devlink_link_to_consumers |
| loading | R2 pointer arithmetic on mem_or_null prohibited, null-check it first | 30 | __kmem_obj_info; acpi_parse_entries_array; alloc_netdev_mqs |
| loading | R8 cannot write into rdonly_untrusted_mem | 30 | __kfifo_in; __kfifo_in_r; bpf_iter_tcp_seq_next |
| loading | R4 !read_ok | 29 | __ext4_msg; _dev_printk; acpi_bios_error |
| loading | math between rdonly_mem pointer and register with unbounded min value is not allowed | 29 | active_load_balance_cpu_stop; amd_pmu_event_map; arch_scale_cpu_capacity |
| loading | R1 is ptr_device invalid negative access: off=-168 | 28 | block_devnode; block_uevent; cache_type_show |
| loading | R3 pointer arithmetic on mem_or_null prohibited, null-check it first | 28 | __bpf_xdp_load_bytes; __execmem_cache_free; copy_from_early_mem |
| loading | R6 pointer arithmetic on mem_or_null prohibited, null-check it first | 26 | __bpf_getsockopt; __vfs_setxattr_noperm; aligned_vread_iter |
| loading | R8 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 26 | __es_insert_extent; __rmqueue_pcplist; acpi_ds_obj_stack_pop_and_delete |
| loading | R2 invalid mem access 'untrusted_ptr_or_null_' | 25 | __serial8250_isa_init_ports; __udp_disconnect; bq_flush_to_queue |
| loading | R7 cannot write into rdonly_untrusted_mem | 25 | __ip_options_compile; __udpv4_gso_segment_csum; acpi_rs_create_pci_routing_table |
| loading | infinite loop detected at insn 10 | 25 | __bpf_map_inc_not_zero; acpi_ps_cleanup_scope; attribute_container_find_class_device |
| loading | R4 cannot write into rdonly_untrusted_mem | 24 | __ip6_local_out; blk_mq_map_hw_queues; bpf_array_map_seq_next |
| loading | infinite loop detected at insn 9 | 24 | __balance_callbacks; acpi_ds_scope_stack_clear; acpi_ns_delete_node |
| loading | R2 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 23 | __trace_remove_event_call; acpi_tb_get_next_table_descriptor; acpi_tb_set_table_loaded_flag |
| loading | R1 invalid mem access 'trusted_ptr_or_null_' | 22 | acpi_ds_init_callbacks; acpi_ps_get_next_arg; backing_file_set_user_path |
| loading | R6 invalid mem access 'trusted_ptr_or_null_' | 22 | __rhashtable_init_noprof; __tcp_sock_set_cork; __tcp_sock_set_nodelay |
| loading | access beyond struct trace_entry at off 24 size 4 | 22 | trace_raw_output_block_rq_completion; trace_raw_output_block_rq_requeue; trace_raw_output_ext4__write_begin |
| loading | math between mem pointer and register with unbounded min value is not allowed | 22 | __hmac_sha256_final; _kprobe_addr; _pci_assign_resource |
| loading | R2 cannot write into rdonly_mem | 21 | __initstub__kmod_signal__453_228_init_sigframe_sizeearly; __initstub__kmod_trampoline__586_1591_init_trampolines7; acpi_install_fixed_event_handler |
| loading | R6 invalid mem access 'mem_or_null' | 21 | __ext4_error; __ext4_grp_locked_error; __pci_size_bars |
| loading | access beyond struct trace_entry at off 16 size 4 | 21 | trace_raw_output_contention_begin; trace_raw_output_contention_end; trace_raw_output_ext4__map_blocks_enter |
| loading | invalid access to memory, mem_size=8 off=8 size=8 | 21 | __memcat_p; acpi_ds_method_data_init_args; alloc_pages_bulk_noprof |
| loading | same insn cannot be used with different pointers | 21 | acpi_device_update_power; acpi_get_handle; acpi_remove_sci_handler |
| loading | R0 cannot write into rdonly_untrusted_mem | 20 | __ftrace_set_clr_event_nolock; __seq_puts; __skb_pad |
| loading | R1 is ptr_inode invalid negative access: off=-72 | 20 | mountinfo_open; mounts_open; mountstats_open |
| loading | infinite loop detected at insn 14 | 20 | __bpf_get_task_stack; __region_intersects; _atomic_dec_and_lock_irqsave |
| loading | R2 !read_ok | 19 | __kprobe_event_add_fields; __warn_printk; _printk |
| loading | R3 invalid mem access 'untrusted_ptr_or_null_' | 19 | __ext4_ext_check; __generic_remap_file_range_prep; __rhashtable_walk_find_next |
| loading | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | 19 | cpu_show_common; cpu_show_gds; cpu_show_indirect_target_selection |
| loading | R8 pointer arithmetic on mem_or_null prohibited, null-check it first | 19 | __btf_array_show; __kfifo_out; __kfifo_out_peek |
| loading | R9 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 19 | __fwnode_link_add; bpf_vlog_reverse_ubuf; find_acceptable_alias |
| loading | access beyond struct trace_entry at off 28 size 4 | 19 | trace_raw_output_block_bio_complete; trace_raw_output_block_bio_remap; trace_raw_output_block_rq_remap |
| loading | infinite loop detected at insn 11 | 19 | __get_wchan; acpi_ns_get_attached_data; blk_set_queue_depth |
| loading | value -2147483648 makes mem pointer be out of bounds | 19 | __d_path; acpi_dev_resource_interrupt; bpf_fmt_stack_mask |
| loading | R1 32-bit pointer arithmetic prohibited | 18 | __mt_destroy; __skb_vlan_pop; __virtio_net_hdr_to_skb |
| loading | R9 cannot write into rdonly_untrusted_mem | 18 | __kfifo_from_user_r; apic_update_irq_cfg; block_commit_write |
| loading | invalid func unknown#704 | 18 | __block_write_full_folio; __ext4_journal_get_create_access; __mod_timer |
| loading | R0 !read_ok | 17 | __initstub__kmod_virtio__357_726_virtio_init1; __memblock_alloc_or_panic; __x64_sys_exit |
| loading | R2 unbounded memory access, make sure to bounds check any such access | 17 | alarm_forward_now; alarm_start_relative; alarm_timer_arm |
| loading | R4 pointer arithmetic on mem_or_null prohibited, null-check it first | 17 | __bpf_skb_load_bytes; __sha256_update; acpi_ds_init_aml_walk |
| loading | R7 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 17 | _free_event; amd_pmu_cpu_dead; cpu_stop_should_run |
| loading | access beyond struct inode at off 512 size 8 | 17 | ovl_d_real; ovl_dentry_lower; ovl_dentry_lowerdata |
| loading | R5 !read_ok | 16 | __btf_verifier_log_type; __ext4_sb_bread_gfp; __ext4_warning |
| loading | infinite loop detected at insn 15 | 16 | __release_sock; __request_resource; acpi_ev_sci_dispatch |
| loading | infinite loop detected at insn 2 | 16 | __printk_cpu_sync_wait; __rq_qos_cleanup; __rq_qos_done |
| loading | infinite loop detected at insn 3 | 16 | __rq_qos_merge; __rq_qos_track; alarm_cancel |
| loading | math between rdonly_trusted_ptr_ pointer and register with unbounded min value is not allowed | 16 | __pci_set_power_state; get_ldops; hvc_console_print |
| loading | value -154618822656 makes rdonly_mem pointer be out of bounds | 16 | __eoi_ioapic_pin; __ioapic_write_entry; alloc_ioapic_saved_registers |
| loading | R1 invalid mem access 'mem_or_null' | 15 | __ioread32_copy; __iowrite64_copy; __parse_nl_addr |
| loading | R1 is ptr_fc_log invalid variable offset: off=16, var_off=(0x0; 0x38) | 15 | cgroup1_parse_param; do_new_mount; fs_param_is_bool |
| loading | R3 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 15 | __es_remove_extent; attach_pid; bpf_tcp_ca_init_member |
| loading | access beyond struct list_head at off 24 size 8 | 15 | __assign_resources_sorted; __ww_mutex_check_waiters; acpi_check_wakeup_handlers |
| loading | invalid access to memory, mem_size=0 off=0 size=8 | 15 | __iowrite64_hi_lo; __iowrite64_lo_hi; __iowrite64be_hi_lo |
| loading | recursive call from btf_field_ranges() to btf_field_ranges() | 15 | btf_field_ranges; check_btf_field_ranges; check_helper_call |
| loading | R1 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 14 | adjust_ptr_min_max_vals; check_kfunc_mem_size_reg; check_map_field_pointer |
| loading | R2 32-bit pointer arithmetic prohibited | 14 | acpi_bus_generate_netlink_event; bpf_modify_return_test2; ctrl_fill_info |
| loading | R3 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 14 | acpi_reallocate_root_table; acpi_tb_find_table; check_deadlock_ABBA |
| loading | R4 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 14 | acpi_pci_link_check_possible; anon_vma_interval_tree_remove; datagram_poll |
| loading | R5 pointer arithmetic on mem_or_null prohibited, null-check it first | 14 | __bpf_xdp_store_bytes; __hmac_sha256_preparekey; __memcpy_flushcache |
| loading | access beyond struct trace_entry at off 32 size 4 | 14 | trace_raw_output_ext4__fallocate_mode; trace_raw_output_ext4__write_end; trace_raw_output_ext4_collapse_range |
| loading | infinite loop detected at insn 13 | 14 | atomic_dec_and_lock; atomic_dec_and_raw_lock; bpf_sk_storage_map_seq_find_next |
| loading | infinite loop detected at insn 8 | 14 | __xas_nomem; cgroup_no_v1; cpuhp_ap_sync_alive |
| loading | struct ctl_table doesn't have field at offset 22 | 14 | bpf_unpriv_handler; neigh_proc_dointvec_ms_jiffies_positive; neigh_proc_dointvec_unres_qlen |
| loading | R1 is ptr_device invalid negative access: off=-8 | 13 | attribute_container_classdev_to_container; dsm_get_label; max_active_show |
| loading | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 13 | __vector_schedule_cleanup; _cpu_down; _cpu_up |
| loading | R4 invalid mem access 'mem_or_null' | 13 | __vfs_getxattr; __vfs_removexattr; acpi_ds_method_data_get_node |
| loading | arg#0 expected pointer to stack or const struct bpf_dynptr | 13 | __bpf_dynptr_data; __bpf_dynptr_data_rw; bpf_copy_from_user_dynptr |
| loading | infinite loop detected at insn 12 | 13 | __blkdev_issue_discard; __get_random_u32_below; acpi_ns_detach_data |
| loading | R0 pointer arithmetic on mem_or_null prohibited, null-check it first | 12 | __siphash_unaligned; anon_inodefs_dname; insn_decode_from_regs |
| loading | R1 is ptr_fwnode_handle invalid negative access: off=-8 | 12 | acpi_attr_is_visible; acpi_ged_request_interrupt; acpi_index_show |
| loading | R3 invalid mem access 'mem_or_null' | 12 | __vfs_setxattr; acpi_ex_extract_from_field; btf_field_range_type |
| loading | R4 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 12 | add_cpu; cpu_capacity_sysctl_add; cpu_capacity_sysctl_remove |
| loading | R5 cannot write into rdonly_untrusted_mem | 12 | __pskb_copy_fclone; __tcp_v4_send_check; __tcp_v6_send_check |
| loading | R6 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 12 | acpi_tb_parse_fadt; fqdir_free_fn; hrtimers_cpu_dying |
| loading | R7 invalid mem access 'untrusted_ptr_or_null_' | 12 | backing_tmpfile_open; ip_local_deliver; kern_sys_bpf |
| loading | R8 invalid mem access 'untrusted_ptr_or_null_' | 12 | acpi_rs_match_vendor_resource; blkdev_direct_IO; pnp_device_probe |
| loading | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 12 | account_system_index_time; acpi_processor_osc; acpi_processor_set_pdc |
| loading | R3 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 11 | addr_to_vb_xa; balance_push; bringup_hibernate_cpu |
| loading | R4 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 11 | ring_buffer_bytes_cpu; ring_buffer_commit_overrun_cpu; ring_buffer_dropped_events_cpu |
| loading | R6 is ptr_inode invalid negative access: off=-144 | 11 | ext4_convert_inline_data; ext4_convert_inline_data_to_extent; ext4_delete_inline_entry |
| loading | R8 is ptr_list_head invalid negative access: off=-16 | 11 | ___slab_alloc; __kmalloc_cache_node_noprof; __kmalloc_cache_noprof |
| loading | access beyond struct inode at off 504 size 8 | 11 | ext4_clear_inode; ext4_inode_attach_jinode; ovl_clear_empty |
| loading | access beyond struct sock at off 712 size 8 | 11 | __inet_stream_connect; netlink_overrun; ping_bind |
| loading | access beyond struct trace_entry at off 32 size 8 | 11 | trace_raw_output_ext4_da_write_folios_end; trace_raw_output_ext4_da_write_folios_start; trace_raw_output_ext4_es_remove_extent |
| loading | access beyond struct trace_entry at off 40 size 8 | 11 | trace_raw_output_dql_stall_detected; trace_raw_output_filelock_lock; trace_raw_output_iomap_dio_rw_begin |
| loading | infinite loop detected at insn 18 | 11 | errseq_set; exclusive_event_init; fprop_fraction_percpu |
| loading | infinite loop detected at insn 24 | 11 | acpi_ut_update_interfaces; ebpfos_ptview_text_poke; folio_wait_writeback |
| loading | invalid access to memory, mem_size=504 off=-144 size=8 | 11 | ext4_clear_blocks; ext4_delete_entry; ext4_destroy_inode |
| loading | invalid func unknown#1408 | 11 | __send_to_port; _set_pages_array; iomap_write_end |
| loading | R1 is ptr_inode invalid negative access: off=-48 | 10 | proc_get_parent_data; proc_misc_d_delete; proc_misc_d_revalidate |
| loading | R7 is ptr_inode invalid negative access: off=-144 | 10 | __ext4_xattr_set_credits; _ext4_get_block; ext4_alloc_file_blocks |
| loading | R7 pointer arithmetic on mem_or_null prohibited, null-check it first | 10 | __hsiphash_unaligned; _get_random_bytes; acpi_tb_scan_memory_for_rsdp |
| loading | R8 is ptr_inode invalid negative access: off=-144 | 10 | check_igot_inode; ext4_do_writepages; ext4_ext_precache |
| loading | access beyond struct scatterlist at off 32 size 8 | 10 | __sg_page_iter_dma_next; __sg_page_iter_next; dma_direct_map_sg |
| loading | access beyond struct trace_entry at off 24 size 8 | 10 | trace_raw_output_ext4__mb_new_pa; trace_raw_output_ext4_free_blocks; trace_raw_output_ext4_fsmap_class |
| loading | infinite loop detected at insn 7 | 10 | blk_mq_free_plug_rqs; bpf_free_backedges; flush_bufs |
| loading | invalid access to memory, mem_size=12 off=12 size=4 | 10 | bpf_core_composites_match; bpf_local_storage_map_check_btf; btf_decl_tag_log |
| loading | invalid size of register spill | 10 | bpf_test_run_xdp_live; devtmpfs_init; ext4_ext_map_blocks |
| loading | math between percpu_untrusted_ptr_ pointer and register with unbounded min value is not allowed | 10 | ___gnet_stats_copy_basic; dev_fetch_sw_netstats; gnet_stats_add_queue |
| loading | R1 unbounded memory access, make sure to bounds check any such access | 9 | alarm_try_to_cancel; atomic_ptr_type_ok; collect_linked_regs |
| loading | R3 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 9 | bpf_explored_state; check_native_callback_arg; check_return_code |
| loading | R3 unbounded memory access, make sure to bounds check any such access | 9 | __acpi_get_override_irq; alarm_expires_remaining; current_device_show |
| loading | R4 invalid mem access 'untrusted_ptr_or_null_' | 9 | __e820__mapped_all; __perf_event_set_bpf_prog; bpf_sock_addr_set_sun_path |
| loading | R5 invalid mem access 'untrusted_ptr_or_null_' | 9 | acpi_hw_get_gpe_status; ext4_mb_normalize_request; filemap_read |
| loading | R8 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 9 | __init_extra_mapping; buffer_exit_cpu_dead; elevator_find_get |
| loading | access beyond struct hlist_node at off 16 size 2 | 9 | pci_find_saved_cap; pci_find_saved_ext_cap; pci_load_saved_state |
| loading | infinite loop detected at insn 19 | 9 | blk_mq_alloc_set_map_and_rqs; device_release_driver_internal; lock_for_kill |
| loading | infinite loop detected at insn 22 | 9 | acpi_ns_delete_children; acpi_ns_find_ini_methods; acpi_ps_build_named_op |
| loading | invalid func unknown#592 | 9 | __ext4_forget; __x64_sys_flock; bpf_btf_get_fd_by_id |
| loading | recursive call from native_pointer_word() to native_pointer_word() | 9 | btf_check_subprog_call; btf_native_pointer_word; btf_native_record_entry_contract |
| loading | value -2147483648 makes trusted_ptr_ pointer be out of bounds | 9 | __static_call_init; apply_alternatives; collect_one_slot |
| loading | R1 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 8 | __srcu_read_unlock; asym_cpu_capacity_scan; bioset_exit |
| loading | R2 invalid mem access 'trusted_ptr_or_null_' | 8 | acpi_ds_obj_stack_pop; fib_route_seq_show; flock_to_posix_lock |
| loading | R4 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 8 | __clocksource_select; find_next; flow_dissector_bpf_prog_attach_check |
| loading | R6 is ptr_callback_head invalid negative access: off=-8 | 8 | __dev_map_entry_free; ext4_destroy_system_zone; free_fib_info_rcu |
| loading | R6 is ptr_inode invalid negative access: off=-72 | 8 | ext4_free_in_core_inode; proc_evict_inode; proc_fd_getattr |
| loading | R7 cannot write into rdonly_mem | 8 | __initstub__kmod_bio__711_2006_init_bio4; acpi_ut_mutex_initialize; do_settimeofday64 |
| loading | access beyond struct __btf_global_storage_1706 at off 8 size 1 | 8 | acpi_ut_is_pci_root_bridge; bpf_struct_ops_map_alloc; btf_is_module |
| loading | access beyond struct bpf_map at off 328 size 8 | 8 | arena_map_direct_value_addr; dev_map_free; fd_array_map_delete_elem |
| loading | access beyond struct bpf_prog at off 96 size 1 | 8 | __do_jit; add_subprog_and_kfunc; adjust_jmp_off |
| loading | access beyond struct list_head at off 264 size 4 | 8 | enable_boot_kprobe_events; event_trace_enable; event_trace_enable_again |
| loading | access beyond struct list_head at off 32 size 8 | 8 | acpi_free_device_properties; acpi_mipi_scan_crs_csi2; bulk_make_private |
| loading | infinite loop detected at insn 17 | 8 | __ip_flush_pending_frames; arch_pci_dev_is_removable; blk_mq_free_sched_ctx_batch |
| loading | infinite loop detected at insn 20 | 8 | idr_for_each; kernfs_name_compare; pci_get_domain_bus_and_slot |
| loading | infinite loop detected at insn 21 | 8 | bpf_prog_get_curr_or_next; elevator_match; filesystems_thaw_callback |
| loading | infinite loop detected at insn 27 | 8 | acpi_walk_resource_buffer; desc_update_last_finalized; ebpfos_rule_resolve |
| loading | infinite loop detected at insn 33 | 8 | __skb_recv_datagram; acpi_enter_sleep_state_s4bios; acpi_ev_update_gpes |
| loading | infinite loop detected at insn 34 | 8 | __genradix_iter_peek_prev; __initstub__kmod_proc__444_476_pci_proc_init6; __synchronize_hardirq |
| loading | infinite loop detected at insn 4 | 8 | __UNIQUE_ID_pci_fixup_video_502; __netlink_seq_next; __pick_last_entity |
| loading | infinite loop detected at insn 5 | 8 | inode_query_iversion; kernfs_vfs_xattr_get; napi_schedule_prep |
| loading | math between ptr_ pointer and register with unbounded min value is not allowed | 8 | bpf_res_spin_unlock; bpf_res_spin_unlock_irqrestore; htab_unlock_bucket |
| loading | recursive call from replace() to resize() | 8 | fib_insert_alias; fib_remove_alias; fib_table_delete |
| loading | sleepable global function __htab_map_lookup_and_delete_batch() called in non-sleepable prog | 8 | htab_lru_map_lookup_and_delete_batch; htab_lru_map_lookup_batch; htab_lru_percpu_map_lookup_and_delete_batch |
| loading | R0 invalid mem access 'mem_or_null' | 7 | execmem_fill_trapping_insns; ip6_compressed_string; jit_fill_hole |
| loading | R0 invalid mem access 'rdonly_untrusted_mem_or_null' | 7 | __get_fs_type; acpi_ns_handle_to_name; apply_event_filter |
| loading | R1 is ptr_inode invalid negative access: off=-648 | 7 | __folio_mark_dirty; __mark_inode_dirty; balance_dirty_pages_ratelimited_flags |
| loading | R2 invalid mem access 'rdonly_mem_or_null' | 7 | bin2hex; hex2bin; iowrite16_rep |
| loading | R3 is ptr_list_head invalid negative access: off=-24 | 7 | __netdev_adjacent_dev_insert; __netdev_update_lower_level; __netdev_update_upper_level |
| loading | R6 cannot write into rdonly_mem | 7 | __initstub__kmod_user__359_261_uid_cache_init4; acpi_ut_mutex_terminate; apic_read_boot_cpu_id |
| loading | R6 invalid mem access 'untrusted_ptr_or_null_' | 7 | acpi_ps_parse_aml; arp_filter; backing_file_open |
| loading | R6 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 7 | mnt_get_count; mnt_get_writers; pgdat_balanced |
| loading | R7 pointer arithmetic on rdonly_untrusted_mem_or_null prohibited, null-check it first | 7 | _kstrtoull; kstrtoll; kstrtoull |
| loading | R9 invalid mem access 'mem_or_null' | 7 | acpi_ut_walk_package_tree; csum_partial; ext4_free_data |
| loading | R9 invalid mem access 'untrusted_ptr_or_null_' | 7 | __follow_mount_rcu; eventfd_read; ext4_llseek |
| loading | R9 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 7 | __getparam_dl; acpi_tb_copy_dsdt; find_lock_later_rq |
| loading | access beyond struct bpf_map at off 320 size 8 | 7 | bpf_map_offload_info_fill; bpf_struct_ops_map_mem_usage; bpf_struct_ops_map_update_elem |
| loading | access beyond struct bpf_map at off 832 size 4 | 7 | __htab_lru_percpu_map_update_elem; __htab_map_lookup_and_delete_elem; htab_lru_map_delete_elem |
| loading | access beyond struct bus_dma_region at off 40 size 8 | 7 | dma_coherent_ok; dma_direct_alloc; dma_direct_free |
| loading | access beyond struct list_head at off 16 size 4 | 7 | eoi_ioapic_pin; flush_sigqueue_mask; quirk_ad1815_mpu_resources |
| loading | access beyond struct sock at off 1160 size 1 | 7 | tcp_cleanup_congestion_control; tcp_enter_cwr; tcp_enter_loss |
| loading | infinite loop detected at insn 25 | 7 | __release_region; create_boot_cache; folio_wait_writeback_killable |
| loading | infinite loop detected at insn 31 | 7 | __nbcon_context_update_unsafe; _credit_init_bits; btf_struct_ids_match |
| loading | invalid access to memory, mem_size=0 off=8 size=8 | 7 | __driver_attach; __sort_r; arch_prepare_bpf_dispatcher |
| loading | R0 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 6 | __change_pid; bpf_sk_storage_ptr; btf_repeat_fields |
| loading | R12 !read_ok | 6 | __ext4_error_file; acpi_ut_predefined_bios_error; acpi_ut_predefined_info |
| loading | R2 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 6 | adjust_reg_min_max_vals; check_buffer_size_reg; check_ctx_access |
| loading | R2 is ptr_list_head invalid negative access: off=-24 | 6 | add_wait_queue; add_wait_queue_priority; netdev_walk_all_lower_dev |
| loading | R2 pointer \|= pointer prohibited | 6 | __trace_trigger_soft_disabled; kernel_can_power_off; native_machine_power_off |
| loading | R3 32-bit pointer arithmetic prohibited | 6 | free_unref_folios; mas_find_child; mas_prev_node |
| loading | R5 invalid mem access 'trusted_ptr_or_null_' | 6 | cg_skb_is_valid_access; flow_dissector_is_valid_access; lwt_is_valid_access |
| loading | R7 invalid mem access 'trusted_ptr_or_null_' | 6 | bdi_set_strict_limit; ext4_fallocate; ext4_fc_record_modified_inode |
| loading | R7 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 6 | blk_mq_sysfs_init; bpf_mem_alloc_percpu_unit_init; bpf_mem_alloc_set_dtor |
| loading | R8 invalid mem access 'trusted_ptr_or_null_' | 6 | __ip_make_skb; ip_make_skb; memblock_add_range |
| loading | access beyond struct btf_type at off 12 size 4 | 6 | array_map_check_btf; btf_find_field_one; btf_int_show |
| loading | access beyond struct inode at off 664 size 2 | 6 | __ext4_expand_extra_isize; __ext4_mark_inode_dirty; ext4_expand_extra_isize_ea |
| loading | access beyond struct rb_node at off 24 size 8 | 6 | __anon_vma_interval_tree_augment_rotate; first_usable_entry; free_rb_tree_fname |
| loading | access beyond struct sock at off 1620 size 4 | 6 | __tcp_push_pending_frames; tcp_event_new_data_sent; tcp_fastretrans_alert |
| loading | access beyond struct trace_entry at off 36 size 4 | 6 | trace_raw_output_ext4_ext_convert_to_initialized_enter; trace_raw_output_ext4_ext_remove_space_done; trace_raw_output_ext4_journal_start_sb |
| loading | access beyond struct trace_entry at off 48 size 8 | 6 | trace_raw_output_global_dirty_state; trace_raw_output_itimer_state; trace_raw_output_mm_vmscan_reclaim_pages |
| loading | infinite loop detected at insn 16 | 6 | __register_nls; __xa_insert; hvc_alloc |
| loading | infinite loop detected at insn 26 | 6 | acpi_ut_interface_terminate; decay_pcp_high; filesystems_freeze_callback |
| loading | infinite loop detected at insn 29 | 6 | do_attribute_container_device_trigger_safe; folio_alloc_buffers; iomap_fail_ioends |
| loading | infinite loop detected at insn 39 | 6 | generic_access_phys; inet_rtm_delroute; perf_get_aux_event |
| loading | invalid access to memory, mem_size=0 off=0 size=1 | 6 | blk_mq_check_expired; iowrite8; kvrealloc_node_align_noprof |
| loading | invalid access to memory, mem_size=4 off=4 size=4 | 6 | bitmap_to_arr32; devm_platform_get_irqs_affinity_release; ring_buffer_event_length |
| loading | invalid access to memory, mem_size=9 off=9 size=1 | 6 | acpi_ev_reg_run; acpi_get_object_info; acpi_install_gpe_block |
| loading | invalid func unknown#1088 | 6 | perf_event_disable; perf_event_enable; perf_event_period |
| loading | invalid func unknown#456 | 6 | __ftrace_event_enable_disable; bdev_getblk; early_init_centaur |
| loading | math between trusted_ptr_ pointer and 8224014511697361600 is not allowed | 6 | end_buffer_write_sync; ext4_end_bitmap_read; ext4_end_buffer_io_sync |
| loading | program must be sleepable to call sleepable kfunc check_zeroed_user | 6 | __x64_sys_file_setattr; __x64_sys_getxattrat; __x64_sys_openat2 |
| loading | program must be sleepable to call sleepable kfunc strncpy_from_user | 6 | bpf_copy_from_user_str; bpf_raw_tp_link_attach; import_xattr_name |
| loading | R1 bitwise operator &= on pointer prohibited | 5 | blk_rq_map_kern; net_mp_niov_clear_page_pool; net_mp_niov_set_dma_addr |
| loading | R1 is ptr_inode invalid negative access: off=-144 | 5 | ext4_da_write_begin; ext4_da_write_end; ext4_ext_index_trans_blocks |
| loading | R1 pointer arithmetic with >>= operator prohibited | 5 | d_alloc_parallel; ip_neigh_gw4; ip_neigh_gw4.30686 |
| loading | R2 invalid mem access 'mem_or_null' | 5 | ext4_xattr_value_same; invoke_bpf_prog; ioread16_rep |
| loading | R3 is ptr_inode invalid negative access: off=-48 | 5 | proc_getattr; proc_readdir; proc_reg_mmap |
| loading | R3 pointer arithmetic with >>= operator prohibited | 5 | __apply_microcode_amd; __ipv4_neigh_lookup_noref; __lookup_mnt |
| loading | R5 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first | 5 | arch_dup_task_struct; detach_if_pending; ip_mc_del1_src |
| loading | R6 is ptr_sched_dl_entity invalid negative access: off=-412 | 5 | dequeue_dl_entity; replenish_dl_entity; setup_new_dl_entity |
| loading | R7 is ptr_list_head invalid negative access: off=-8 | 5 | __tty_hangup; shadow_lru_isolate; shrink_folio_list |
| loading | R8 cannot write into rdonly_mem | 5 | acpi_ev_initialize_events; assign_irq_vector_any_locked; match_devname_and_update_preferred_console |
| loading | R8 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 5 | __zone_set_pageset_high_and_batch; allow_direct_reclaim; bdev_count_inflight_rw |
| loading | R9 32-bit pointer arithmetic prohibited | 5 | __free_frozen_pages; __skb_flow_dissect; __udp4_lib_err_encap |
| loading | R9 is ptr_list_head invalid negative access: off=-8 | 5 | acpi_nvs_for_each_region; check_all_holdout_tasks; event_triggers_post_call |
| loading | R9 pointer arithmetic on mem_or_null prohibited, null-check it first | 5 | __set_task_comm; acpi_rs_convert_resources_to_aml; blake2s_compress |
| loading | access beyond struct __btf_global_storage_2519 at off 6 size 1 | 5 | __initstub__kmod_panic__388_898_alloc_taint_buf2; alloc_taint_buf; pcie_port_pm_setup |
| loading | access beyond struct bpf_link at off 80 size 8 | 5 | bpf_entry_link_update; bpf_xdp_link_release; bpf_xdp_link_update |
| loading | access beyond struct list_head at off 56 size 8 | 5 | cgroup_migrate_prepare_dst; devm_is_action_added; futex_wake |
| loading | access beyond struct list_head at off 76 size 4 | 5 | __hw_addr_ref_unsync_dev; __hw_addr_sync; __hw_addr_sync_dev |
| loading | access beyond struct sock at off 1376 size 4 | 5 | __tcp_close; tcp_check_urg; tcp_eat_skb |
| loading | access beyond struct sock at off 1600 size 4 | 5 | tcp_fastopen_add_skb; tcp_inq_hint; tcp_queue_rcv |
| loading | access beyond struct sock at off 1604 size 4 | 5 | tcp_chrono_stop; tcp_init_cwnd_reduction; tcp_rate_check_app_limited |
| loading | access beyond struct sock at off 1860 size 1 | 5 | tcp_fastopen_active_detect_blackhole; tcp_fastopen_active_disable_ofo_check; tcp_fastopen_active_should_disable |
| loading | access beyond struct sock at off 784 size 8 | 5 | ip_flush_pending_frames; raw_destroy; unix_dgram_disconnected |
| loading | access beyond struct trace_entry at off 40 size 4 | 5 | trace_raw_output_devres; trace_raw_output_ext4__es_extent; trace_raw_output_ext4_es_insert_delayed_extent |
| loading | access beyond struct trace_entry at off 44 size 4 | 5 | trace_raw_output_ext4_ext_convert_to_initialized_fastpath; trace_raw_output_ext4_ext_handle_unwritten_extents; trace_raw_output_ext4_fc_track_range |
| loading | access beyond struct trace_entry at off 56 size 8 | 5 | trace_raw_output_mm_shrink_slab_end; trace_raw_output_percpu_alloc_percpu; trace_raw_output_writeback_queue_io |
| loading | infinite loop detected at insn 0 | 5 | acpi_ut_stricmp; hrtimer_active; panic_smp_self_stop |
| loading | infinite loop detected at insn 1 | 5 | __rq_qos_queue_depth_changed; cgroup_disable; find_next_ancestor |
| loading | infinite loop detected at insn 28 | 5 | __acpi_acquire_global_lock; acpi_gpe_apply_masked_gpes; cleanup_timers |
| loading | infinite loop detected at insn 6 | 5 | __UNIQUE_ID_chromeos_save_apl_pci_l1ss_capability_574; __wait_on_bit; pci_resize_resource |
| loading | invalid access to memory, mem_size=0 off=-8 size=8 | 5 | bpf_mem_free; bpf_mem_free_rcu; devres_get |
| loading | invalid access to memory, mem_size=8 off=536870904 size=8 | 5 | cache_ap_offline; cache_ap_online; set_cpu_sibling_map |
| loading | invalid read from stack R2 off=0 size=1 | 5 | netdev_port_same_parent_id; ovl_create_temp; perf_event_comm |
| loading | value -1374389534720 makes ptr_ pointer be out of bounds | 5 | rcu_check_boost_fail; rcu_dump_cpu_stacks; rcu_dump_rcu_node_tree |
| loading | R0 invalid mem access 'untrusted_ptr_or_null_' | 4 | map_check_btf; perf_event__header_size; record_imprecise |
| loading | R0 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 4 | __check_mem_access; check_map_access_type; maybe_fork_scalars |
| loading | R1 is ptr_inode invalid negative access: off=-32 | 4 | ovl_dir_cache; ovl_dir_cache_free; ovl_lowerdata_redirect |
| loading | R1 is ptr_list_head invalid negative access: off=-8 | 4 | cgroup_task_count; kset_find_obj; netdev_lower_get_first_private_rcu |
| loading | R2 is ptr_inode invalid negative access: off=-144 | 4 | ext4_link; ext4_map_create_blocks; ext4_mb_scan_groups_xa_range |
| loading | R2 is ptr_inode invalid negative access: off=-648 | 4 | file_ra_state_init; filemap_writeback; generic_fadvise |
| loading | R2 is ptr_list_head invalid negative access: off=-8 | 4 | __cgroup_task_count; cgroup_destroy_locked; cgroup_update_frozen |
| loading | R2 pointer arithmetic on rdonly_untrusted_mem_or_null prohibited, null-check it first | 4 | bpf_d_path; cgroup_max_depth_write; cgroup_max_descendants_write |
| loading | R3 cannot write into rdonly_mem | 4 | acpi_install_notify_handler; acpi_ut_release_mutex; pcibios_set_cache_line_size |
| loading | R3 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 4 | __inet_twsk_schedule; blk_stat_add_callback; part_stat_read_all |
| loading | R4 bitwise operator \|= on pointer prohibited | 4 | __metadata_dst_init; __tlb_remove_folio_pages; __tlb_remove_folio_pages_size |
| loading | R4 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 4 | check_map_access; check_stack_read; find_prev_entry |
| loading | R4 is ptr_list_head invalid negative access: off=-24 | 4 | change_gro_flush_timeout; decay_va_pool_node; netdev_compute_master_upper_features |
| loading | R4 pointer arithmetic on percpu_ptr_or_null_ prohibited, null-check it first | 4 | dec_node_page_state; inc_node_page_state; refresh_cpu_vm_stats |
| loading | R4 unbounded memory access, make sure to bounds check any such access | 4 | inactive_is_low; iter_active_depths_differ; nmi_handle |
| loading | R5 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 4 | assign_vector_locked; softnet_get_online; topology_add_dev |
| loading | R5 pointer arithmetic on ptr_or_null_ prohibited, null-check it first | 4 | rcu_init_one; si_mem_available; sync_global_pgds |
| loading | R7 invalid mem access 'mem_or_null' | 4 | __ext4_error_inode; bpf_test_timer_continue; get_max_inline_xattr_value_size |
| loading | R7 is ptr_list_head invalid negative access: off=-16 | 4 | __netlink_deliver_tap; event_enable_unregister_trigger; perf_ctx_disable |
| loading | R8 32-bit pointer arithmetic prohibited | 4 | ext4_try_to_trim_range; icmp_ext_append; multi_src_setup |
| loading | R8 invalid mem access 'mem_or_null' | 4 | copy_remote_vm_str; mangle_path; pci_vc_save_restore_dwords |
| loading | access beyond struct __btf_global_storage_2502 at off 5 size 1 | 4 | io_delay_param; parse_acpi; resource_string |
| loading | access beyond struct fetch_insn at off 16 size 4 | 4 | finalize_fetch_insn; process_fetch_insn; traceprobe_free_probe_arg |
| loading | access beyond struct inode at off 520 size 8 | 4 | __create_dir; eventfs_root_lookup; tracefs_setattr |
| loading | access beyond struct list_head at off 32 size 4 | 4 | __flush_itimer_signals; find_port_by_vtermno; mb_cache_destroy |
| loading | access beyond struct list_head at off 48 size 8 | 4 | find_dr; pcibios_scan_root; x86_pci_root_bus_node |
| loading | access beyond struct list_head at off 64 size 8 | 4 | __dequeue_signal; __show_fd_locks; clocksource_suspend |
| loading | access beyond struct page at off 64 size 8 | 4 | __pmd_alloc; __pte_alloc_kernel; __pud_alloc |
| loading | access beyond struct pmu at off 352 size 8 | 4 | __intel_pmu_enable_all; intel_guest_get_msrs; intel_pmu_enable_all |
| loading | access beyond struct resource at off 88 size 8 | 4 | devm_platform_get_and_ioremap_resource; platform_get_irq_affinity; platform_get_mem_or_io |
| loading | access beyond struct sock at off 1128 size 8 | 4 | tcp_connect; tcp_finish_connect; tcp_init_transfer |
| loading | access beyond struct sock at off 1168 size 1 | 4 | __tcp_cleanup_rbuf; __tcp_sock_set_quickack; tcp_event_data_recv |
| loading | access beyond struct sock at off 2156 size 4 | 4 | tcp_sacktag_one; tcp_try_undo_dsack; tcp_try_undo_loss |
| loading | access beyond struct sock at off 2240 size 8 | 4 | tcp_done; tcp_rearm_rto; tcp_retransmit_timer |
| loading | access beyond struct sock at off 936 size 4 | 4 | tcp_conn_request; udp_flush_pending_frames; udp_splice_eof |
| loading | access beyond struct sock at off 944 size 8 | 4 | inet_csk_accept; inet_csk_listen_stop; inet_csk_reqsk_queue_add |
| loading | access beyond struct virtqueue at off 216 size 8 | 4 | virtqueue_map_mapping_error; virtqueue_map_need_sync; virtqueue_map_sync_single_range_for_cpu |
| loading | access beyond struct virtqueue at off 72 size 4 | 4 | add_inbuf; virtqueue_add; virtqueue_disable_cb |
| loading | infinite loop detected at insn 23 | 4 | acpi_ev_remove_all_sci_handlers; fwnode_graph_devcon_matches; serial_base_port_set_tx |
| loading | infinite loop detected at insn 37 | 4 | acpi_ut_remove_interface; bio_attempt_back_merge; qdisc_reset |
| loading | infinite loop detected at insn 42 | 4 | find_next_res; iomem_map_sanity_check; pcie_flr |
| loading | infinite loop detected at insn 43 | 4 | bio_attempt_discard_merge; pci_find_dvsec_capability; peernet2id_alloc |
| loading | infinite loop detected at insn 46 | 4 | arch_stack_walk; arg_merge_offsets; compare_pnp_id |
| loading | infinite loop detected at insn 49 | 4 | __bpf_lru_list_rotate; dev_valid_name; iomap_bmap |
| loading | infinite loop detected at insn 52 | 4 | __traverse_mounts; intel_arch_events_quirk; walk_iomem_res_desc |
| loading | invalid access to memory, mem_size=16 off=16 size=1 | 4 | __ip_options_echo; acpi_ut_verify_cdat_checksum; ext4_xattr_list_entries |
| loading | invalid access to memory, mem_size=16 off=16 size=8 | 4 | acpi_ex_system_memory_space_handler; drop_collected_paths; netlink_policy_dump_loop |
| loading | invalid access to memory, mem_size=8 off=4088 size=8 | 4 | ident_pmd_init; ident_pud_init; phys_pmd_init |
| loading | invalid func unknown#832 | 4 | get_pi_state; skb_orphan_partial; tcp_read_skb |
| loading | invalid read from stack R1 off=0 size=1 | 4 | devt_from_devname; nla_put_ifalias; proc_task_name |
| loading | sleepable global function ethtool_rxnfc_copy_struct() called in non-sleepable prog | 4 | ethtool_get_rxfh_fields; ethtool_get_rxnfc; ethtool_set_rxfh_fields |
| loading | sleepable global function path_listxattrat() called in non-sleepable prog | 4 | __x64_sys_flistxattr; __x64_sys_listxattr; __x64_sys_listxattrat |
| loading | sleepable global function path_removexattrat() called in non-sleepable prog | 4 | __x64_sys_fremovexattr; __x64_sys_lremovexattr; __x64_sys_removexattr |
| loading | struct vring_virtqueue_split doesn't have field at offset 36 | 4 | virtqueue_add_indirect_packed; virtqueue_kick_prepare_packed; vp_notify_with_data |
| loading | value -1683627180032 makes rdonly_mem pointer be out of bounds | 4 | serial8250_get_port; serial8250_resume_port; serial8250_setup_port |
| loading | value -2147483648 makes fp pointer be out of bounds | 4 | acpi_sleep_init; dbg_pnp_show_option; kernel_bind |
| loading | R0 32-bit pointer arithmetic prohibited | 3 | bpf_fentry_test4; bpf_fentry_test5; bpf_fentry_test6 |
| loading | R1 is ptr_inode invalid negative access: off=-218 | 3 | __read_extent_tree_block; ext4_ext_calc_credits_for_single_extent; ext4_ext_try_to_merge_right |
| loading | R1 is ptr_inode invalid negative access: off=-40 | 3 | proc_sys_compare; proc_sys_delete; proc_sys_revalidate |
| loading | R1 is ptr_kobject invalid negative access: off=-24 | 3 | netdev_queue_get_ownership; netdev_queue_namespace; netdev_queue_release |
| loading | R1 must be a rcu pointer | 3 | bpf_task_work_schedule; bpf_task_work_schedule_resume; bpf_task_work_schedule_signal |
| loading | R2 is ptr_list_head invalid negative access: off=-32 | 3 | gro_find_complete_by_type; gro_find_receive_by_type; unix_collect_skb |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x144f0; 0x8) | 3 | p4_pmu_disable_all; p4_pmu_enable_all; x86_pmu_enable_all |
| loading | R3 is ptr_xa_node invalid variable offset: off=40, var_off=(0x0; 0x7f8) | 3 | __xas_next; __xas_prev; delete_node |
| loading | R4 bitwise operator &= on pointer prohibited | 3 | kvfree_rcu_cb; mb_clear_bits; mb_set_bits |
| loading | R4 invalid mem access 'trusted_ptr_or_null_' | 3 | __ip_append_data; __pci_read_base; bpf_skb_is_valid_access |
| loading | R5 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 3 | bpf_sk_storage_lookup; cgroup_storage_lookup; task_storage_lookup |
| loading | R5 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 3 | irq_matrix_alloc; irq_matrix_alloc_managed; pcpu_freelist_init |
| loading | R6 invalid mem access 'scalar_or_null' | 3 | posix_clock_ioctl; posix_clock_poll; posix_clock_read |
| loading | R6 is ptr_inode invalid negative access: off=-218 | 3 | ext4_ext_insert_extent; ext4_ext_try_to_merge; ext4_split_convert_extents |
| loading | R6 is ptr_inode invalid negative access: off=-40 | 3 | ext4_ext_truncate; ext4_ind_truncate; proc_sys_call_handler |
| loading | R6 is ptr_tk_fast invalid variable offset: off=8, var_off=(0x0; 0x38) | 3 | ktime_get_mono_fast_ns; ktime_get_raw_fast_ns; ktime_get_real_fast_ns |
| loading | R6 is ptr_work_struct invalid negative access: off=-8 | 3 | acpi_os_execute_deferred; irq_affinity_notify; sock_diag_broadcast_destroy_work |
| loading | R7 32-bit pointer arithmetic prohibited | 3 | bio_add_vmalloc_chunk; ext4_mb_seq_groups_show; tracing_stats_read |
| loading | R7 is ptr_inode invalid negative access: off=-48 | 3 | proc_reg_open; proc_root_lookup; seq_open_net |
| loading | R7 is ptr_list_head invalid negative access: off=-56 | 3 | blk_mq_try_issue_list_directly; clockevents_resume; timekeeping_resume |
| loading | R8 is ptr_inode invalid negative access: off=-72 | 3 | call_proc_get_link; map_files_d_revalidate; tid_fd_revalidate |
| loading | access beyond struct __btf_global_storage_2523 at off 4 size 1 | 3 | fw_devlink_setup; nonx32_setup; srbds_parse_cmdline |
| loading | access beyond struct bpf_map at off 320 size 4 | 3 | array_map_direct_value_meta; array_map_get_hash; bpf_iter_init_array_map |
| loading | access beyond struct bpf_map at off 328 size 4 | 3 | bloom_map_push_elem; sock_hash_delete_elem; sock_hash_free |
| loading | access beyond struct bpf_map at off 516 size 4 | 3 | bpf_struct_ops_link_create; bpf_struct_ops_map_delete_elem; bpf_struct_ops_map_link_update |
| loading | access beyond struct bpf_prog at off 1128 size 8 | 3 | __bpf_offload_dev_match; bpf_offload_dev_match; bpf_offload_prog_map_match |
| loading | access beyond struct btf_type at off 16 size 4 | 3 | __btf_struct_show; btf_array_log; btf_struct_show |
| loading | access beyond struct callback_head at off 16 size 8 | 3 | free_event_rcu; rcu_free_sheaf; rcu_free_sheaf_nobarn |
| loading | access beyond struct cftype at off 216 size 1 | 3 | cgroup_add_dfl_cftypes; cgroup_add_legacy_cftypes; cgroup_exit_cftypes |
| loading | access beyond struct dir_context at off 32 size 4 | 3 | filldir; filldir64; fillonedir |
| loading | access beyond struct e820_table at off 2624 size 8 | 3 | arch_remove_reservations; e820__print_table; e820_search_gap |
| loading | access beyond struct e820_table at off 2640 size 4 | 3 | __initstub__kmod_e820__450_822_e820__register_nvs_regions1; e820__range_remove; e820__register_nvs_regions |
| loading | access beyond struct inode at off 564 size 4 | 3 | ext4_da_reserve_space; ext4_da_update_reserve_space; ext4_rereserve_cluster |
| loading | access beyond struct list_head at off 104 size 4 | 3 | aggr_post_handler; aggr_pre_handler; opt_pre_handler |
| loading | access beyond struct list_head at off 20 size 4 | 3 | add_pin_to_irq_node; io_apic_level_ack_pending; replace_pin_at_irq_node |
| loading | access beyond struct list_head at off 40 size 8 | 3 | flow_block_cb_is_busy; flow_block_cb_setup_simple; pnp_clean_resource_table |
| loading | access beyond struct list_head at off 80 size 4 | 3 | __hw_addr_ref_sync_dev; __hw_addr_sync_multiple; pci_bus_insert_busn_res |
| loading | access beyond struct list_head at off 96 size 8 | 3 | devres_close_group; devres_release_group; devres_remove_group |
| loading | access beyond struct llist_node at off 8 size 8 | 3 | do_free_init; free_all; trigger_data_free_queued_locked |
| loading | access beyond struct sock at off 1364 size 4 | 3 | __tcp_check_space; tcp_check_reno_reordering; tcp_try_keep_open |
| loading | access beyond struct sock at off 1368 size 4 | 3 | tcp_add_reno_sack; tcp_check_sack_reordering; tcp_try_to_open |
| loading | access beyond struct sock at off 1374 size 1 | 3 | __tcp_select_window; tcp_grow_window; tcp_set_rcvlowat |
| loading | access beyond struct sock at off 1392 size 4 | 3 | tcp_enter_recovery; tcp_retransmit_skb; tcp_tsq_write |
| loading | access beyond struct sock at off 1576 size 1 | 3 | tcp_data_ecn_check; tcp_ecn_rcv_synack; tcp_write_xmit |
| loading | access beyond struct sock at off 720 size 4 | 3 | __ip4_datagram_connect; inet_getname; netlink_insert |
| loading | access beyond struct trace_entry at off 12 size 1 | 3 | trace_raw_output_vector_activate; trace_raw_output_vector_setup; trace_raw_output_vector_teardown |
| loading | access beyond struct trace_entry at off 16 size 1 | 3 | trace_raw_output_hrtimer_rearm; trace_raw_output_module_request; trace_raw_output_x86_fpu |
| loading | access beyond struct trace_entry at off 80 size 8 | 3 | trace_raw_output_balance_dirty_pages; trace_raw_output_bdi_dirty_ratelimit; trace_raw_output_mm_vmscan_lru_shrink_inactive |
| loading | access beyond struct tracepoint_func at off 32 size 8 | 3 | __traceiter_mm_shrink_slab_start; __traceiter_mm_vmscan_lru_shrink_active; __traceiter_x86_platform_ipi_exit |
| loading | access beyond struct tty_port at off 364 size 4 | 3 | uart_carrier_raised; uart_dtr_rts; uart_free_xmit_buf |
| loading | access beyond struct vfsmount at off 200 size 8 | 3 | __do_loopback; clone_private_mount; mnt_warn_timestamp_expiry |
| loading | access beyond struct vfsmount at off 252 size 4 | 3 | finish_automount; kern_unmount; mntput |
| loading | access beyond struct work_struct at off 32 size 8 | 3 | drain_dead_softirq_workfn; fserror_worker; once_deferred |
| loading | access beyond struct work_struct at off 40 size 8 | 3 | async_run_entry_fn; bpf_token_put_deferred; work_for_cpu_fn |
| loading | arg#0 expected pointer to map value or allocated object | 3 | bpf_list_push_back_impl; bpf_list_push_front_impl; bpf_rbtree_add_impl |
| loading | cannot access ptr member match with moff 264 in struct regex with off 264 size 1 | 3 | regex_match_end; regex_match_front; regex_match_full |
| loading | cannot access ptr member predicate_op with moff 16 in struct acpi_control_state with off 16 size 4 | 3 | acpi_ps_has_completed_scope; acpi_ps_parse_loop; acpi_ps_pop_scope |
| loading | infinite loop detected at insn 30 | 3 | execmem_set_direct_map_valid; netdev_nl_queue_dump_one; uart_change_line_settings |
| loading | infinite loop detected at insn 32 | 3 | acpi_ex_start_trace_method; data_alloc; glob_match_str |
| loading | infinite loop detected at insn 36 | 3 | register_chrdev_region; resource_is_exclusive; try_one_irq |
| loading | infinite loop detected at insn 40 | 3 | __skb_send_sock; icmp_global_allow; traverse |
| loading | infinite loop detected at insn 47 | 3 | __lookup_slow; acpi_ev_execute_reg_methods; mas_erase |
| loading | infinite loop detected at insn 55 | 3 | __filemap_fdatawait_range; blk_mq_flush_plug_list; ext4_xattr_set |
| loading | infinite loop detected at insn 56 | 3 | __genradix_iter_peek; iomap_fiemap; walk_page_mapping |
| loading | infinite loop detected at insn 57 | 3 | acpi_hw_extended_sleep; netdev_stat_queue_sum; software_node_graph_get_next_endpoint |
| loading | infinite loop detected at insn 58 | 3 | fwnode_graph_get_endpoint_by_id; iomap_read_folio; ovl_dir_read |
| loading | infinite loop detected at insn 59 | 3 | execmem_cache_alloc_locked; pirq_enable_irq; shmem_unlock_mapping |
| loading | invalid access to memory, mem_size=0 off=0 size=4 | 3 | copy_map_value; iowrite32; iowrite32be |
| loading | invalid access to memory, mem_size=128 off=4080 size=8 | 3 | __pci_reset_function_locked; pci_reset_function_locked; pci_try_reset_function |
| loading | invalid access to memory, mem_size=2 off=2 size=1 | 3 | __static_call_transform; acpi_ex_get_name_string; traceprobe_parse_event_name |
| loading | invalid access to memory, mem_size=24 off=24 size=8 | 3 | __get_xps_queue_idx; bpf_xdp_pull_data; longest_prefix_match |
| loading | invalid access to memory, mem_size=3 off=3 size=1 | 3 | ip4_addr_string_sa; ip6_addr_string_sa; rtc_str |
| loading | invalid access to memory, mem_size=64 off=64 size=8 | 3 | __rht_bucket_nested; nested_bucket_table_free; rht_bucket_nested_insert |
| loading | invalid access to memory, mem_size=8 off=152 size=8 | 3 | rtnl_ensure_unique_netns; rtnl_link_get_net_capable; rtnl_link_get_net_ifla |
| loading | invalid access to memory, mem_size=8 off=16 size=8 | 3 | nh_check_attr_group; nh_grp_hw_stats_report_delta; param_array_free |
| loading | invalid access to memory, mem_size=8 off=8 size=4 | 3 | acpi_parse_ioapic; acpi_parse_sapic; groups_search |
| loading | invalid func unknown#840 | 3 | actions_show; features_show.26422; seq_show |
| loading | recursive call from __btf_scalar_region() to __btf_scalar_region() | 3 | __btf_scalar_region; btf_core_scalar_global; btf_type_is_scalar_region |
| loading | recursive call from __skb_datagram_iter() to __skb_datagram_iter() | 3 | __skb_datagram_iter; skb_copy_and_csum_datagram_msg; skb_copy_datagram_iter |
| loading | recursive call from free_ext_idx() to free_ext_idx() | 3 | ext4_ext_migrate; free_ext_block; free_ext_idx |
| loading | sleepable global function do_faccessat() called in non-sleepable prog | 3 | __x64_sys_access; __x64_sys_faccessat; __x64_sys_faccessat2 |
| loading | sleepable global function do_fchmodat() called in non-sleepable prog | 3 | __x64_sys_chmod; __x64_sys_fchmodat; __x64_sys_fchmodat2 |
| loading | sleepable global function path_getxattrat() called in non-sleepable prog | 3 | __x64_sys_fgetxattr; __x64_sys_getxattr; __x64_sys_lgetxattr |
| loading | sleepable global function path_setxattrat() called in non-sleepable prog | 3 | __x64_sys_fsetxattr; __x64_sys_lsetxattr; __x64_sys_setxattr |
| loading | value -2302102470656 makes trusted_ptr_ pointer be out of bounds | 3 | bpf_check_cfg; call_instance; init_func_state |
| loading | value -85899345920 makes rdonly_mem pointer be out of bounds | 3 | __cpuhp_invoke_callback_range; __cpuhp_state_add_instance_cpuslocked; cpuhp_issue_call |
| loading | R0 bitwise operator \|= on pointer prohibited | 2 | bpf_sk_redirect_hash; rb_update_pages |
| loading | R0 is ptr_device invalid negative access: off=-168 | 2 | blk_lookup_devt; disk_seqf_start |
| loading | R0 unbounded memory access, make sure to bounds check any such access | 2 | blake2s_final; entity_lag |
| loading | R1 bitwise operator ^= on pointer prohibited | 2 | __pci_config_acs; pci_enable_acs |
| loading | R1 invalid mem access 'btf_func' | 2 | tcp_sacktag_skip; tcp_undo_cwnd_reduction |
| loading | R1 invalid mem access 'ptr_or_null_' | 2 | __register_binfmt; trace_event_update_all |
| loading | R1 invalid mem access 'rdonly_untrusted_mem_or_null' | 2 | event_trigger_parse_num; skb_checksum_setup |
| loading | R1 is ptr_device invalid negative access: off=-136 | 2 | part_partition_show; part_ro_show |
| loading | R1 is ptr_device invalid negative access: off=-16 | 2 | match_dev_by_label; match_dev_by_uuid |
| loading | R1 is ptr_device invalid negative access: off=-968 | 2 | net_get_ownership; net_namespace |
| loading | R1 is ptr_inode invalid negative access: off=-8 | 2 | ovl_dentry_needs_data_copy_up_locked; proc_ns_readlink |
| loading | R1 is ptr_list_head invalid negative access: off=-24 | 2 | __locks_wake_up_blocks; __wake_up_common |
| loading | R1 is ptr_ns_common invalid negative access: off=-64 | 2 | pidns_owner; userns_owner |
| loading | R1 is ptr_pglist_data invalid variable offset: off=96, var_off=(0x0; 0xfc0) | 2 | dec_zone_page_state; inc_zone_page_state |
| loading | R1 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 2 | pid_nr_ns; task_active_pid_ns |
| loading | R1 is ptr_wait_queue_entry invalid negative access: off=-8 | 2 | ep_poll_callback; pollwake |
| loading | R1 must be a known constant | 2 | bpf_obj_new_impl; bpf_percpu_obj_new_impl |
| loading | R2 invalid mem access 'ptr_or_null_' | 2 | fork_init; kmsg_dump_register |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x144f0; 0x8) | 2 | __amd_pmu_enable_all; x86_pmu_handle_irq |
| loading | R2 is ptr_blk_mq_ctx invalid variable offset: off=68, var_off=(0x0; 0x1fffe) | 2 | blk_mq_dequeue_from_ctx; blk_mq_hctx_mark_pending |
| loading | R2 is ptr_device_driver invalid negative access: off=-32 | 2 | auxiliary_bus_shutdown; platform_remove |
| loading | R2 is ptr_device_driver invalid negative access: off=-40 | 2 | acpi_bus_match; auxiliary_bus_remove |
| loading | R2 is ptr_ext4_ext_path invalid variable offset: off=16, var_off=(0x0; 0x3ffff0) | 2 | ext4_ext_find_goal; ext4_ext_replay_shrink_inode |
| loading | R2 is ptr_htab_elem invalid variable offset: off=48, var_off=(0x0; 0xfffffff8) | 2 | check_and_cancel_fields; free_htab_elem |
| loading | R2 is ptr_inode invalid negative access: off=-218 | 2 | ext4_ext_correct_indexes; ext4_split_extent_at |
| loading | R2 is ptr_inode invalid negative access: off=-52 | 2 | __track_inode; __track_range |
| loading | R2 is ptr_nlattr invalid variable offset: off=-1, var_off=(0x0; 0xffff) | 2 | fib_metrics_match; ip_fib_metrics_init |
| loading | R2 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 2 | page_pool_alloc_netmems; page_pool_update_nid |
| loading | R2 is ptr_sock invalid negative access: off=-56 | 2 | udp_get_next; udp_seq_next |
| loading | R2 is ptr_sock_reuseport invalid variable offset: off=48, var_off=(0x0; 0x7fff8) | 2 | reuseport_add_sock; reuseport_resurrect |
| loading | R3 bitwise operator \|= on pointer prohibited | 2 | __dst_destroy_metrics_generic; disk_event_uevent |
| loading | R3 invalid mem access 'ptr_or_null_' | 2 | __initstub__kmod_binfmt_elf__468_2142_init_elf_binfmt1; __initstub__kmod_binfmt_script__305_156_init_script_binfmt1 |
| loading | R3 is ptr_list_head invalid negative access: off=-16 | 2 | acpi_table_attr_init; event_enable_register_trigger |
| loading | R3 is ptr_scatterlist invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 2 | __sg_alloc_table; __sg_free_table |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 2 | ring_buffer_read_page; ring_buffer_reset_cpu |
| loading | R4 cannot write into rdonly_mem | 2 | fold_diff; mp_register_ioapic |
| loading | R4 is ptr_inode invalid negative access: off=-48 | 2 | proc_reg_llseek; proc_reg_unlocked_ioctl |
| loading | R4 is ptr_list_head invalid negative access: off=-8 | 2 | __pause_named_trigger; change_napi_defer_hard_irqs |
| loading | R4 is ptr_x86_topology_system invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 2 | topology_get_logical_id; topology_unit_count |
| loading | R4 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 2 | __drain_all_pages; zone_pcp_reset |
| loading | R4 pointer arithmetic on rdonly_untrusted_mem_or_null prohibited, null-check it first | 2 | cpu_parse_early_param; parse_set_clear_cpuid |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 2 | bpf_fetch_kfunc_arg_meta; bpf_get_kfunc_addr |
| loading | R5 is ptr_inode invalid negative access: off=-48 | 2 | proc_reg_read; proc_reg_write |
| loading | R5 is ptr_xa_node invalid variable offset: off=48, var_off=(0x0; 0x1f8) | 2 | xas_next_entry.28412; xas_next_entry.28433 |
| loading | R6 is ptr_bpf_map invalid variable offset: off=320, var_off=(0x0; 0x7fffffff8) | 2 | bpf_fd_reuseport_array_update_elem; reuseport_array_delete_elem |
| loading | R6 is ptr_callback_head invalid negative access: off=-16 | 2 | __bpf_event_entry_free; rcu_free_slab |
| loading | R6 is ptr_callback_head invalid negative access: off=-32 | 2 | neigh_hash_free_rcu; rcu_free_pool |
| loading | R6 is ptr_device invalid negative access: off=-168 | 2 | part_release; printk_all_partitions |
| loading | R6 is ptr_device invalid negative access: off=-8 | 2 | attribute_container_add_attrs; attribute_container_remove_attrs |
| loading | R6 is ptr_device invalid negative access: off=-968 | 2 | netdev_lock_store; threaded_store |
| loading | R6 is ptr_inode invalid negative access: off=-48 | 2 | proc_get_inode; proc_setattr |
| loading | R6 is ptr_list_head invalid negative access: off=-24 | 2 | __netdev_adjacent_dev_remove; __netdev_adjacent_dev_unlink_neighbour |
| loading | R6 is ptr_list_head invalid negative access: off=-40 | 2 | dev_alloc_name; dev_prep_valid_name |
| loading | R6 is ptr_mod_tree_node invalid negative access: off=-16 | 2 | __mod_tree_insert; mod_tree_insert |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-24 | 2 | var_wake_function; wake_bit_function |
| loading | R6 unbounded memory access, make sure to bounds check any such access | 2 | __smpboot_create_thread; base64_decode |
| loading | R7 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 2 | blk_mq_delay_run_hw_queue; rt_cpu_seq_next |
| loading | R7 is ptr_device invalid negative access: off=-136 | 2 | devt_from_partuuid; part_uevent |
| loading | R7 is ptr_inode invalid negative access: off=-160 | 2 | ext4_xattr_block_find; ext4_xattr_get_block |
| loading | R7 is ptr_inode invalid negative access: off=-40 | 2 | ext4_dio_write_end_io; proc_sys_open |
| loading | R7 is ptr_inode invalid negative access: off=-64 | 2 | proc_fd_instantiate; proc_fdinfo_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-72 | 2 | proc_fdinfo_permission; proc_tid_comm_permission |
| loading | R7 is ptr_inode invalid negative access: off=-8 | 2 | ovl_verify_lowerdata; proc_ns_instantiate |
| loading | R7 is ptr_list_head invalid negative access: off=-88 | 2 | arch_optimize_kprobes; copy_tree |
| loading | R7 pointer arithmetic with <<= operator prohibited | 2 | folio_copy; folio_mc_copy |
| loading | R7 unbounded memory access, make sure to bounds check any such access | 2 | alarm_start; native_call_arg_reg |
| loading | R8 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 2 | migrate_to_reboot_cpu; rt_cpu_seq_start |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-16 | 2 | software_node_notify; software_node_notify_remove |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | acpi_dma_get_range; acpi_pci_bridge_d3 |
| loading | R8 is ptr_inode invalid negative access: off=-40 | 2 | proc_sys_lookup; proc_sys_permission |
| loading | R8 is ptr_list_head invalid negative access: off=-768 | 2 | blk_mq_alloc_sched_res_batch; blk_mq_free_sched_res_batch |
| loading | R8 is ptr_list_head invalid negative access: off=-8 | 2 | event_triggers_call; vp_vring_interrupt |
| loading | R8 unbounded memory access, make sure to bounds check any such access | 2 | copy_strings_kernel; dname_to_vma_addr |
| loading | R9 cannot write into rdonly_mem | 2 | __add_preferred_console; add_preferred_console |
| loading | R9 is ptr_inode invalid negative access: off=-40 | 2 | proc_sys_getattr; proc_sys_poll |
| loading | R9 is ptr_list_head invalid negative access: off=-16 | 2 | ctx_resched; perf_ctx_sched_task_cb |
| loading | R9 is ptr_work_struct invalid negative access: off=-224 | 2 | ext4_discard_work; wb_update_bandwidth_workfn |
| loading | R9 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 2 | pcpu_freelist_populate; rcu_tasks_kthread |
| loading | R9 unbounded memory access, make sure to bounds check any such access | 2 | ioapic_resume; unregister_nmi_handler |
| loading | access beyond struct (anon) at off 0 size 8 | 2 | ext4_has_journal_option; get_proc_net |
| loading | access beyond struct __btf_global_storage_2513 at off 13 size 1 | 2 | license_is_gpl_compatible; t_show.8961 |
| loading | access beyond struct __btf_global_storage_2534 at off 3 size 1 | 2 | acpi_enforce_resources_setup; regs_query_register_offset |
| loading | access beyond struct __btf_global_storage_2543 at off 9 size 1 | 2 | btf_is_projection_of; tsc_setup |
| loading | access beyond struct acpi_resource_irq at off 5 size 4 | 2 | acpi_dev_resource_memory; acpi_resource_to_address64 |
| loading | access beyond struct bpf_array at off 336 size 8 | 2 | array_map_free; fd_array_map_free |
| loading | access beyond struct bpf_insn at off 8 size 1 | 2 | add_kfunc_in_insns; bpf_jit_get_call_exception |
| loading | access beyond struct bpf_link at off 104 size 4 | 2 | bpf_netns_link_release; bpf_netns_link_update_prog |
| loading | access beyond struct bpf_map at off 340 size 4 | 2 | bpf_insn_array_adjust; bpf_insn_array_adjust_after_remove |
| loading | access beyond struct bpf_map at off 416 size 8 | 2 | trie_delete_elem; trie_update_elem |
| loading | access beyond struct bpf_operations_set at off 32 size 8 | 2 | bpf_operations_find; operations_set_rcu |
| loading | access beyond struct bpf_prog at off 97 size 1 | 2 | bpf_int_jit_compile; check_and_resolve_insns |
| loading | access beyond struct callback_head at off 16 size 4 | 2 | perf_pending_task; tlb_remove_table_rcu |
| loading | access beyond struct ctl_table_set at off 112 size 8 | 2 | ipc_permissions; ipc_set_ownership |
| loading | access beyond struct device at off 484 size 4 | 2 | fw_devlink_dev_sync_state; virtio_uevent |
| loading | access beyond struct device_attribute at off 32 size 8 | 2 | device_store_int; device_store_ulong |
| loading | access beyond struct device_driver at off 160 size 8 | 2 | remove_id_store; virtio_check_driver_offered_feature |
| loading | access beyond struct elevator_tags at off 8 size 8 | 2 | blk_mq_free_sched_tags; blk_mq_init_sched |
| loading | access beyond struct elf64_phdr at off 56 size 4 | 2 | maximum_alignment; total_mapping_size |
| loading | access beyond struct event_constraint at off 64 size 4 | 2 | intel_pmu_check_dyn_constr; zhaoxin_get_event_constraints |
| loading | access beyond struct folio_batch at off 256 size 8 | 2 | folio_batch_remove_exceptionals; truncate_folio_batch_exceptionals |
| loading | access beyond struct fwnode_handle at off 112 size 8 | 2 | software_node_get_named_child_node; software_node_get_next_child |
| loading | access beyond struct fwnode_handle at off 96 size 4 | 2 | acpi_fwnode_device_is_available; acpi_get_next_present_subnode |
| loading | access beyond struct hlist_nulls_node at off 48 size 8 | 2 | lookup_elem_raw; lookup_nulls_elem_raw |
| loading | access beyond struct inode at off 666 size 2 | 2 | ext4_convert_inline_data_nolock; ext4_destroy_inline_data_nolock |
| loading | access beyond struct kern_ipc_perm at off 224 size 8 | 2 | do_shm_rmid; freeque |
| loading | access beyond struct kiocb at off 144 size 8 | 2 | aio_complete_rw; kiocb_set_cancel_fn |
| loading | access beyond struct kiocb at off 56 size 8 | 2 | backing_aio_queue_completion; backing_aio_rw_complete |
| loading | access beyond struct kprobe at off 128 size 8 | 2 | kill_kprobe; unoptimize_kprobe |
| loading | access beyond struct kprobe at off 160 size 8 | 2 | optimize_kprobe; pre_handler_kretprobe |
| loading | access beyond struct list_head at off 184 size 8 | 2 | tcp_gro_lookup; udp_gro_receive |
| loading | access beyond struct list_head at off 24 size 4 | 2 | acpi_irq_get_penalty; barn_shrink |
| loading | access beyond struct list_head at off 352 size 8 | 2 | trace_event_enable_cmd_record; trace_event_enable_tgid_record |
| loading | access beyond struct list_head at off 368 size 1 | 2 | acpi_disable_wakeup_devices; acpi_enable_wakeup_devices |
| loading | access beyond struct list_head at off 48 size 4 | 2 | print_event_fields; pt_event_addr_filters_validate |
| loading | access beyond struct list_head at off 664 size 8 | 2 | dev_getbyhwaddr_rcu; pcibios_fixup_bus |
| loading | access beyond struct list_head at off 88 size 4 | 2 | __trace_early_add_events; event_trace_add_tracer |
| loading | access beyond struct list_head at off 88 size 8 | 2 | ip_sublist_rcv; reap_dying_workers |
| loading | access beyond struct netdev_hw_addr_list at off 32 size 1 | 2 | __hw_addr_del_ex; __hw_addr_lookup |
| loading | access beyond struct nlmsghdr at off 16 size 1 | 2 | rtnl_bridge_dellink; rtnl_bridge_setlink |
| loading | access beyond struct pci_device_id at off 40 size 4 | 2 | pci_dev_present; pci_match_id |
| loading | access beyond struct property_entry at off 32 size 8 | 2 | property_entries_free; property_entry_get |
| loading | access beyond struct rb_node at off 28 size 4 | 2 | range_it_insert; range_tree_find |
| loading | access beyond struct rb_node at off 32 size 1 | 2 | __hw_addr_insert; __hw_addr_sync_one |
| loading | access beyond struct rb_node at off 64 size 8 | 2 | inet_frag_pull_head; inet_frag_reasm_prepare |
| loading | access beyond struct request at off 292 size 4 | 2 | virtblk_add_req_batch; virtblk_complete_batch |
| loading | access beyond struct slab at off 64 size 8 | 2 | __free_slab; free_slab |
| loading | access beyond struct sock at off 1120 size 8 | 2 | tcp_init_congestion_control; tcp_set_ca_state |
| loading | access beyond struct sock at off 1136 size 8 | 2 | inet_csk_listen_start; tcp_cleanup_ulp |
| loading | access beyond struct sock at off 1192 size 4 | 2 | __tcp_retransmit_skb; tcp_mtup_init |
| loading | access beyond struct sock at off 1236 size 4 | 2 | cubictcp_acked; cubictcp_cwnd_event_tx_start |
| loading | access beyond struct sock at off 1312 size 4 | 2 | tcp_push; tcp_send_mss |
| loading | access beyond struct sock at off 1356 size 4 | 2 | cubictcp_recalc_ssthresh; tcp_reno_undo_cwnd |
| loading | access beyond struct sock at off 1384 size 4 | 2 | tcp_process_tlp_ack; tcp_send_loss_probe |
| loading | access beyond struct sock at off 1398 size 2 | 2 | tcp_peek_len; tcp_urg |
| loading | access beyond struct sock at off 1432 size 8 | 2 | tcp_fast_path_check; tcp_prune_ofo_queue |
| loading | access beyond struct sock at off 1476 size 4 | 2 | bpf_sol_tcp_setsockopt; tcp_update_skb_after_send |
| loading | access beyond struct sock at off 1512 size 4 | 2 | tcp_send_fin; tcp_skb_entail |
| loading | access beyond struct sock at off 1577 size 1 | 2 | tcp_init_sock; tcp_splice_eof |
| loading | access beyond struct sock at off 1608 size 4 | 2 | tcp_ld_RTO_revert; tcp_write_wakeup |
| loading | access beyond struct sock at off 1684 size 2 | 2 | tcp_dsack_extend; tcp_dsack_set |
| loading | access beyond struct sock at off 1856 size 1 | 2 | tcp_delack_timer_handler; tcp_sack_compress_send_ack |
| loading | access beyond struct sock at off 1857 size 2 | 2 | tcp_fastopen_cookie_check; tcp_fastopen_defer_connect |
| loading | access beyond struct sock at off 2248 size 8 | 2 | bpf_sock_ops_get_syn; sol_tcp_sockopt |
| loading | access beyond struct sock at off 760 size 4 | 2 | inet_csk_get_port; udp_lib_get_port |
| loading | access beyond struct sock at off 904 size 8 | 2 | unix_dgram_peer_wake_disconnect; unix_dgram_peer_wake_me |
| loading | access beyond struct sock at off 928 size 8 | 2 | udp_queue_rcv_skb; udp_sendmsg |
| loading | access beyond struct sock at off 952 size 8 | 2 | udp_lib_hash4; udp_unhash4 |
| loading | access beyond struct task_struct at off 2512 size 8 | 2 | arch_release_task_struct; xfpregs_set |
| loading | access beyond struct timer_list at off 40 size 8 | 2 | neigh_proxy_process; writeout_period |
| loading | access beyond struct trace_entry at off 18 size 2 | 2 | trace_raw_output_inet_sk_error_report; trace_raw_output_sk_data_ready |
| loading | access beyond struct trace_entry at off 23 size 1 | 2 | trace_ctxwake_hex; trace_ctxwake_raw |
| loading | access beyond struct trace_event_call at off 136 size 8 | 2 | disable_trace_kprobe; enable_trace_kprobe |
| loading | access beyond struct trace_print_flags at off 24 size 8 | 2 | trace_print_flags_seq; trace_print_symbols_seq |
| loading | access beyond struct uart_port at off 624 size 2 | 2 | serial8250_handle_irq_locked; serial8250_tx_empty |
| loading | access beyond struct uart_port at off 664 size 8 | 2 | serial8250_em485_config; serial8250_start_tx |
| loading | access beyond struct virtio_device at off 576 size 8 | 2 | vp_finalize_features; vp_find_vqs |
| loading | access beyond struct virtio_device at off 752 size 8 | 2 | vp_modern_disable_vq_and_reset; vp_set_vq_affinity |
| loading | access beyond struct virtqueue at off 66 size 1 | 2 | virtqueue_kick; virtqueue_notify |
| loading | access beyond struct virtqueue at off 96 size 1 | 2 | virtqueue_enable_cb_delayed; virtqueue_enable_cb_prepare |
| loading | access beyond the end of member drop_hb_ref (mend:129) in struct futex_q with off 128 size 8 | 2 | __futex_wait; futex_lock_pi |
| loading | access beyond the end of member type (mend:4) in struct bpf_reg_state with off 0 size 8 | 2 | maybe_widen_reg; regsafe |
| loading | arg#0 has pointer tag, but is not a pointer type | 2 | release_pages; rtc_tm_to_ktime |
| loading | arg#0 reference type('STRUCT console') is ambiguous | 2 | nbcon_kthread_func; try_enable_preferred_console |
| loading | arg#1 has pointer tag, but is not a pointer type | 2 | ethtool_check_max_channel; zero_fill_bio_iter |
| loading | arg#1 pointer type STRUCT msi_msg must point to scalar, or struct with scalar | 2 | ioapic_configure_entry; msi_domain_set_affinity |
| loading | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | 2 | __d_add; d_add |
| loading | infinite loop detected at insn 110 | 2 | acpi_ds_delete_walk_state; query_matching_vma |
| loading | infinite loop detected at insn 35 | 2 | early_parse_cmdline; region_intersects |
| loading | infinite loop detected at insn 38 | 2 | uart_startup; walk_system_ram_range |
| loading | infinite loop detected at insn 41 | 2 | arch_prepare_kprobe; kobject_uevent_env |
| loading | infinite loop detected at insn 44 | 2 | __rmap_walk_file; sb_notify_work |
| loading | infinite loop detected at insn 50 | 2 | walk_mem_res; walk_system_ram_res |
| loading | infinite loop detected at insn 51 | 2 | __report_bad_irq; cpu_clock_sample_group |
| loading | infinite loop detected at insn 54 | 2 | ip_finish_output; skb_queue_purge_reason |
| loading | infinite loop detected at insn 61 | 2 | fqdir_pre_exit; swiotlb_init_late |
| loading | infinite loop detected at insn 63 | 2 | bpf_get_linfo_file_line; mas_alloc_cyclic |
| loading | infinite loop detected at insn 71 | 2 | in_intr; pci_device_add |
| loading | infinite loop detected at insn 72 | 2 | pci_bus_generic_read_dev_vendor_id; pcibios_fixup_irqs |
| loading | infinite loop detected at insn 74 | 2 | __free_pages_memory; pci_af_flr |
| loading | infinite loop detected at insn 77 | 2 | __filemap_add_folio; cgroup_kill_write |
| loading | infinite loop detected at insn 78 | 2 | pci_dev_wait; pci_match_device |
| loading | infinite loop detected at insn 98 | 2 | acpi_ds_init_field_objects; acpi_hw_legacy_sleep |
| loading | invalid access to memory, mem_size=0 off=0 size=2 | 2 | iowrite16; iowrite16be |
| loading | invalid access to memory, mem_size=0 off=24 size=8 | 2 | __netdev_nl_sock_priv_init; acpi_ns_walk_namespace |
| loading | invalid access to memory, mem_size=10 off=10 size=2 | 2 | arg_track_eq; verbose_arg_track |
| loading | invalid access to memory, mem_size=16 off=16 size=4 | 2 | __sock_cmsg_send; rb_validate_buffer |
| loading | invalid access to memory, mem_size=32 off=32 size=8 | 2 | copy_text_view; refresh_text_view |
| loading | invalid access to memory, mem_size=320 off=320 size=8 | 2 | reuseport_array_lookup_elem; ringbuf_map_mem_usage |
| loading | invalid access to memory, mem_size=4 off=4 size=1 | 2 | gen_new_estimator; nla_strcmp |
| loading | invalid access to memory, mem_size=48 off=48 size=8 | 2 | __reuseport_detach_sock; reuseport_detach_sock |
| loading | invalid access to memory, mem_size=504 off=-32 size=8 | 2 | __ext4_ext_dirty; ext4_swap_extents |
| loading | invalid access to memory, mem_size=56 off=65535 size=1 | 2 | acpi_rs_get_resource_source; acpi_rs_set_resource_source |
| loading | invalid access to memory, mem_size=712 off=1512 size=4 | 2 | sock_set_timestamping; tcp_stream_memory_free |
| loading | invalid access to memory, mem_size=712 off=1600 size=4 | 2 | tcp_data_ready; tcp_send_ack |
| loading | invalid access to memory, mem_size=72 off=72 size=8 | 2 | acpi_data_show; free_buf |
| loading | invalid access to memory, mem_size=8 off=120 size=8 | 2 | ip_tunnel_netlink_encap_parms; ndo_dflt_fdb_add |
| loading | invalid access to memory, mem_size=8 off=24 size=8 | 2 | free_pids; rtnl_dev_get |
| loading | invalid access to memory, mem_size=8 off=248 size=8 | 2 | lookup; rtnl_create_link |
| loading | invalid access to memory, mem_size=8 off=268435448 size=8 | 2 | bitmap_string; ident_p4d_init |
| loading | invalid access to memory, mem_size=80 off=80 size=8 | 2 | tcx_link_fdinfo; tcx_link_fill_info |
| loading | invalid access to memory, mem_size=9216 off=9216 size=4 | 2 | clear_IO_APIC; setup_IO_APIC_irqs |
| loading | invalid access to memory, mem_size=9216 off=9240 size=4 | 2 | mp_find_ioapic; mp_ioapic_registered |
| loading | invalid func unknown#1072 | 2 | check_move_unevictable_folios; move_folios_to_lru |
| loading | invalid func unknown#1296 | 2 | __ext4_journal_get_write_access; __xdp_return |
| loading | invalid func unknown#1792 | 2 | native_get_debugreg; native_set_debugreg |
| loading | invalid func unknown#448 | 2 | acpi_ut_copy_simple_object; readahead_expand |
| loading | invalid func unknown#912 | 2 | exit_mmap; tcp_disconnect |
| loading | invalid func unknown#944 | 2 | shmem_file_splice_read; update_backups |
| loading | invalid unbounded variable-offset write to stack R2 | 2 | dev_map_enqueue_multi; dev_map_redirect_multi |
| loading | math between percpu_mem pointer and register with unbounded min value is not allowed | 2 | fib_nh_common_init; rt_fibinfo_free_cpus |
| loading | math between untrusted_ptr_ pointer and 7046029254386353131 is not allowed | 2 | folio_wait_bit_common; folio_wake_bit |
| loading | recursive call from __btf_same_scalar_layout() to __btf_same_scalar_layout() | 2 | __btf_same_scalar_layout; btf_same_scalar_layout |
| loading | recursive call from __skb_splice_bits() to __skb_splice_bits() | 2 | __skb_splice_bits; skb_splice_bits |
| loading | recursive call from bpf_core_match_member() to bpf_core_match_member() | 2 | bpf_core_calc_relo_insn; bpf_core_match_member |
| loading | recursive call from cell_layout() to cell_layout() | 2 | cell_layout; process_kf_arg_ptr_to_btf_id |
| loading | recursive call from cell_layout.12353() to cell_layout.12353() | 2 | bpf_operations_update; cell_layout.12353 |
| loading | recursive call from eventfs_set_attrs() to eventfs_set_attrs() | 2 | eventfs_remount; eventfs_set_attrs |
| loading | recursive call from operations_fields() to operations_fields() | 2 | operations_alloc; operations_fields |
| loading | recursive call from parse_probe_arg() to parse_probe_arg() | 2 | parse_probe_arg; traceprobe_parse_probe_arg |
| loading | sleepable global function __copy_siginfo_from_user() called in non-sleepable prog | 2 | __x64_sys_rt_sigqueueinfo; __x64_sys_rt_tgsigqueueinfo |
| loading | sleepable global function __get_old_timespec32() called in non-sleepable prog | 2 | get_old_itimerspec32; get_old_timespec32 |
| loading | sleepable global function bpf_raw_tp_link_attach() called in non-sleepable prog | 2 | bpf_raw_tracepoint_open; link_create |
| loading | sleepable global function bpf_test_init() called in non-sleepable prog | 2 | bpf_prog_test_run_flow_dissector; bpf_prog_test_run_xdp |
| loading | sleepable global function copy_mnt_id_req() called in non-sleepable prog | 2 | __x64_sys_listmount; __x64_sys_statmount |
| loading | sleepable global function copy_msghdr_from_user() called in non-sleepable prog | 2 | ___sys_recvmsg; ___sys_sendmsg |
| loading | sleepable global function copy_uabi_to_xstate() called in non-sleepable prog | 2 | copy_sigframe_from_user_to_xstate; copy_uabi_from_kernel_to_xstate |
| loading | sleepable global function do_futimesat() called in non-sleepable prog | 2 | __x64_sys_futimesat; __x64_sys_utimes |
| loading | sleepable global function do_readlinkat() called in non-sleepable prog | 2 | __x64_sys_readlink; __x64_sys_readlinkat |
| loading | sleepable global function do_sched_setscheduler() called in non-sleepable prog | 2 | __x64_sys_sched_setparam; __x64_sys_sched_setscheduler |
| loading | sleepable global function do_sys_openat2() called in non-sleepable prog | 2 | __x64_sys_creat; do_sys_open |
| loading | sleepable global function do_sys_poll() called in non-sleepable prog | 2 | __x64_sys_poll; do_restart_poll |
| loading | sleepable global function ethtool_get_any_eeprom() called in non-sleepable prog | 2 | ethtool_get_eeprom; ethtool_get_module_eeprom |
| loading | sleepable global function futex2_setup_timeout() called in non-sleepable prog | 2 | __x64_sys_futex_wait; __x64_sys_futex_waitv |
| loading | sleepable global function mem_rw() called in non-sleepable prog | 2 | mem_read; mem_write |
| loading | sleepable global function simple_attr_write_xsigned() called in non-sleepable prog | 2 | simple_attr_write; simple_attr_write_signed |
| loading | struct vring_virtqueue_split doesn't have field at offset 38 | 2 | virtqueue_enable_cb_delayed_packed; virtqueue_enable_cb_prepare_packed |
| loading | unreachable insn 36 | 2 | bpf_strnlen; strncpy_from_kernel_nofault |
| loading | unreachable insn 48 | 2 | bpf_strcspn; bpf_strspn |
| loading | unreachable insn 65 | 2 | __x64_sys_pselect6; iovec_from_user |
| loading | value -2302102470656 makes mem pointer be out of bounds | 2 | btf_prepare_func_args; native_subprog_result_type |
| loading | Global function bpf_trace_run12() with 13 > 5 args. Buggy compiler. | 1 | bpf_trace_run12 |
| loading | Global function format_decode() return value not void or scalar. Only those are supported. | 1 | format_decode |
| loading | Global function next_tgid() return value not void or scalar. Only those are supported. | 1 | next_tgid |
| loading | Global function rtnl_fill_ifinfo() with 13 > 5 args. Buggy compiler. | 1 | rtnl_fill_ifinfo |
| loading | R0 bitwise operator &= on pointer prohibited | 1 | ring_buffer_meta_scratch |
| loading | R0 cannot write into rdonly_mem | 1 | ntp_adjtimex |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22e00; 0x1ff) | 1 | put_callchain_entry |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=20482, var_off=(0x0; 0xfff8) | 1 | perf_arch_instruction_pointer |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | ebpfos_ptview_irq_exit |
| loading | R0 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_obj_stack_push |
| loading | R0 is ptr_btf_id_set8 invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | btf_kfunc_id_set_contains |
| loading | R0 is ptr_btf_struct_metas invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | btf_find_struct_meta |
| loading | R0 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffc0) | 1 | module_bug_finalize |
| loading | R0 is ptr_inode invalid negative access: off=-144 | 1 | ext4_fileattr_set |
| loading | R0 is ptr_inode invalid negative access: off=-48 | 1 | proc_reg_get_unmapped_area |
| loading | R0 is ptr_irq_info invalid variable offset: off=2, var_off=(0x0; 0xffffffffffffffff) | 1 | pcibios_lookup_irq |
| loading | R0 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_bind_sb_channel_queue |
| loading | R0 is ptr_nlattr invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | diag_get |
| loading | R0 is ptr_rb_node invalid negative access: off=-16 | 1 | ns_tree_lookup_rcu |
| loading | R0 is ptr_rb_node invalid negative access: off=-32 | 1 | anon_vma_interval_tree_insert |
| loading | R0 is ptr_rb_node invalid negative access: off=-56 | 1 | vma_interval_tree_insert |
| loading | R0 pointer arithmetic on btf_func_or_null prohibited, null-check it first | 1 | bpf_jit_binary_pack_hdr |
| loading | R0 pointer arithmetic on percpu_ptr_or_null_ prohibited, null-check it first | 1 | refresh_zone_stat_thresholds |
| loading | R0 pointer arithmetic on rdonly_untrusted_mem_or_null prohibited, null-check it first | 1 | bitmap_parse |
| loading | R0 pointer arithmetic with >>= operator prohibited | 1 | sx_hashfn |
| loading | R1 bitwise operator \|= on pointer prohibited | 1 | mt_free_walk |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | napi_skb_cache_put |
| loading | R1 is ptr_acpi_walk_state invalid variable offset: off=864, var_off=(0x0; 0x7f8) | 1 | acpi_ds_eval_data_object_operands |
| loading | R1 is ptr_bio invalid negative access: off=-24 | 1 | iomap_split_ioend |
| loading | R1 is ptr_bpf_operations_set invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | bpf_operations_set_id |
| loading | R1 is ptr_bpf_verifier_env invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | scc_visit_lookup |
| loading | R1 is ptr_callback_head invalid negative access: off=-136 | 1 | destroy_sched_domains_rcu |
| loading | R1 is ptr_callback_head invalid negative access: off=-16 | 1 | __bpf_tramp_image_put_rcu_tasks |
| loading | R1 is ptr_callback_head invalid negative access: off=-168 | 1 | sk_reuseport_prog_free_rcu |
| loading | R1 is ptr_callback_head invalid negative access: off=-24 | 1 | futex_ref_rcu |
| loading | R1 is ptr_cgroup invalid variable offset: off=776, var_off=(0x0; 0x3fffffff8) | 1 | bpf_cgroup_ancestor |
| loading | R1 is ptr_ctl_table_set invalid negative access: off=-376 | 1 | net_ctl_permissions |
| loading | R1 is ptr_device invalid negative access: off=-160 | 1 | part_inflight_show |
| loading | R1 is ptr_device invalid negative access: off=-176 | 1 | part_size_show |
| loading | R1 is ptr_device invalid negative access: off=-184 | 1 | part_start_show |
| loading | R1 is ptr_device invalid negative access: off=-48 | 1 | fw_devlink_no_driver |
| loading | R1 is ptr_device invalid negative access: off=-480 | 1 | operstate_show |
| loading | R1 is ptr_device_driver invalid negative access: off=-48 | 1 | auxiliary_bus_probe |
| loading | R1 is ptr_event_counter invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | acpi_global_event_handler |
| loading | R1 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_free_space |
| loading | R1 is ptr_hlist_node invalid negative access: off=-98 | 1 | blk_mq_hctx_notify_offline |
| loading | R1 is ptr_hrtimer invalid negative access: off=-288 | 1 | napi_watchdog |
| loading | R1 is ptr_hrtimer_cpu_base invalid variable offset: off=120, var_off=(0x200; 0x40) | 1 | hrtimer_bases_first |
| loading | R1 is ptr_inode invalid negative access: off=-104 | 1 | sockfs_setattr |
| loading | R1 is ptr_inode invalid negative access: off=-108 | 1 | shmem_write_begin |
| loading | R1 is ptr_inode invalid negative access: off=-16 | 1 | shmem_undo_range |
| loading | R1 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_get_redirect |
| loading | R1 is ptr_inode invalid negative access: off=-56 | 1 | ext4_fc_init_inode |
| loading | R1 is ptr_inode invalid negative access: off=-616 | 1 | bdev_file_open_by_path |
| loading | R1 is ptr_inode invalid negative access: off=-64 | 1 | proc_fd_link |
| loading | R1 is ptr_inode invalid negative access: off=-640 | 1 | loop_update_limits |
| loading | R1 is ptr_irq_work invalid negative access: off=-8 | 1 | free_deferred_objects |
| loading | R1 is ptr_kiocb invalid negative access: off=-8 | 1 | lo_rw_aio_complete |
| loading | R1 is ptr_kobject invalid negative access: off=-100 | 1 | pci_dev_attrs_are_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-1216 | 1 | netdev_phys_is_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-8 | 1 | wq_sysfs_is_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-86 | 1 | pcie_dev_attrs_are_visible |
| loading | R1 is ptr_kobject invalid negative access: off=-95 | 1 | pci_bridge_attrs_are_visible |
| loading | R1 is ptr_kthread_work invalid negative access: off=-8 | 1 | wait_rcu_exp_gp |
| loading | R1 is ptr_list_head invalid negative access: off=-112 | 1 | blk_mq_alloc_and_init_hctx |
| loading | R1 is ptr_list_head invalid negative access: off=-208 | 1 | netif_close_many |
| loading | R1 is ptr_list_head invalid negative access: off=-40 | 1 | show_one_workqueue |
| loading | R1 is ptr_list_head invalid negative access: off=-836 | 1 | dequeue_pushable_task |
| loading | R1 is ptr_lruvec invalid negative access: off=-3840 | 1 | lruvec_lru_size |
| loading | R1 is ptr_mm_struct invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | get_old_pud |
| loading | R1 is ptr_net invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __unix_find_socket_byname |
| loading | R1 is ptr_net_device invalid variable offset: off=1904, var_off=(0x0; 0xffffffff0) | 1 | dev_xdp_prog_id |
| loading | R1 is ptr_nlattr invalid variable offset: off=0, var_off=(0x0; 0x1fffc) | 1 | nla_find |
| loading | R1 is ptr_ns_common invalid negative access: off=-32 | 1 | ipcns_owner |
| loading | R1 is ptr_ns_common invalid negative access: off=-56 | 1 | utsns_owner |
| loading | R1 is ptr_ns_common invalid negative access: off=-88 | 1 | netns_owner |
| loading | R1 is ptr_pid invalid variable offset: off=128, var_off=(0x0; 0xffffffff0) | 1 | propagate_has_child_subreaper |
| loading | R1 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 1 | pid_task |
| loading | R1 is ptr_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | x86_pmu_event_init |
| loading | R1 is ptr_rb_node invalid negative access: off=-104 | 1 | elv_rb_find |
| loading | R1 is ptr_rb_node invalid negative access: off=-16 | 1 | free_vmap_area_rb_augment_cb_propagate |
| loading | R1 is ptr_rb_node invalid negative access: off=-32 | 1 | anon_vma_interval_tree_iter_first |
| loading | R1 is ptr_rb_node invalid negative access: off=-56 | 1 | vma_interval_tree_iter_first |
| loading | R1 is ptr_rb_node invalid negative access: off=-8 | 1 | bdi_get_by_id |
| loading | R1 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_earliest_pushable_dl_task |
| loading | R1 is ptr_scatterlist invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 1 | sg_init_table |
| loading | R1 is ptr_task_struct invalid variable offset: off=2314, var_off=(0x0; 0x7fff8) | 1 | x86_fsgsbase_read_task |
| loading | R1 is ptr_task_struct invalid variable offset: off=2368, var_off=(0x0; 0x18) | 1 | ptrace_get_debugreg |
| loading | R1 is ptr_upper_chunk invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | trace_pid_list_clear |
| loading | R1 is ptr_wait_queue_entry invalid negative access: off=-672 | 1 | unix_dgram_peer_wake_relay |
| loading | R1 is ptr_work_struct invalid negative access: off=-120 | 1 | sk_psock_backlog |
| loading | R1 is ptr_work_struct invalid negative access: off=-16 | 1 | purge_vmap_node |
| loading | R1 is ptr_work_struct invalid negative access: off=-168 | 1 | bpf_prog_put_deferred |
| loading | R1 is ptr_work_struct invalid negative access: off=-32 | 1 | prog_array_map_clear_deferred |
| loading | R1 is ptr_work_struct invalid negative access: off=-48 | 1 | mb_cache_shrink_worker |
| loading | R1 is ptr_work_struct invalid negative access: off=-64 | 1 | iomap_dio_complete_work |
| loading | R1 is ptr_work_struct invalid negative access: off=-80 | 1 | bpf_wq_work |
| loading | R1 is ptr_x86_hybrid_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | intel_pmu_filter |
| loading | R1 pointer += pointer prohibited | 1 | journal_end_buffer_io_sync |
| loading | R1 pointer arithmetic on btf_func_or_null prohibited, null-check it first | 1 | bpf_jit_free |
| loading | R1 pointer arithmetic on percpu_mem_or_null prohibited, null-check it first | 1 | unregister_wide_hw_breakpoint |
| loading | R1 pointer arithmetic on percpu_ptr_or_null_ prohibited, null-check it first | 1 | rcu_tasks_torture_stats_print |
| loading | R2 bitwise operator \|= on pointer prohibited | 1 | rt_mutex_init_proxy_locked |
| loading | R2 is ptr_acpi_generic_state invalid variable offset: off=16, var_off=(0x0; 0x38) | 1 | acpi_ds_result_push |
| loading | R2 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_call_control_method |
| loading | R2 is ptr_apply_wqattrs_ctx invalid variable offset: off=40, var_off=(0x0; 0x8) | 1 | apply_wqattrs_cleanup |
| loading | R2 is ptr_arg_track invalid variable offset: off=9, var_off=(0x0; 0xffffffffe) | 1 | clear_stack_for_all_offs |
| loading | R2 is ptr_bio invalid negative access: off=-24 | 1 | iomap_init_ioend |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | bpf_free_kfunc_btf_tab |
| loading | R2 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | bpf_selem_unlink_storage_nolock_misc |
| loading | R2 is ptr_bpf_native_abi invalid variable offset: off=36, var_off=(0x0; 0xff0) | 1 | bpf_native_abi_plan |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x7; 0x1ffffffff8) | 1 | bpf_remove_insns |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=3310, var_off=(0x0; 0x7fffffffff0) | 1 | check_fastcall_stack_contract |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=80, var_off=(0x0; 0x7fffffff8) | 1 | __add_used_map |
| loading | R2 is ptr_btf_kfunc_kop_set invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | btf_kfunc_kop_set_contains |
| loading | R2 is ptr_callback_head invalid variable offset: off=16, var_off=(0x0; 0x8) | 1 | release_callchain_buffers_rcu |
| loading | R2 is ptr_device invalid negative access: off=-152 | 1 | pci_sort_bf_cmp |
| loading | R2 is ptr_device_driver invalid negative access: off=-24 | 1 | platform_shutdown |
| loading | R2 is ptr_device_driver invalid negative access: off=-56 | 1 | pnp_bus_match |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=56, var_off=(0x0; 0x3fffc0) | 1 | is_core_symbol |
| loading | R2 is ptr_fwnode_handle invalid negative access: off=-8 | 1 | dev_add_physical_location |
| loading | R2 is ptr_inode invalid negative access: off=-152 | 1 | find_group_orlov |
| loading | R2 is ptr_inode invalid negative access: off=-220 | 1 | ext4_ext_tree_init |
| loading | R2 is ptr_inode invalid negative access: off=-48 | 1 | proc_get_link |
| loading | R2 is ptr_inode invalid negative access: off=-616 | 1 | blkdev_mmap_prepare |
| loading | R2 is ptr_inode invalid negative access: off=-8 | 1 | proc_ns_get_link |
| loading | R2 is ptr_inode invalid negative access: off=-96 | 1 | unix_get_socket |
| loading | R2 is ptr_insn invalid variable offset: off=0, var_off=(0x0; 0x1ff) | 1 | insn_get_opcode |
| loading | R2 is ptr_irq_work invalid negative access: off=-16 | 1 | worker_for_call_rcu |
| loading | R2 is ptr_list_head invalid negative access: off=-30 | 1 | dev_add_offload |
| loading | R2 is ptr_list_head invalid negative access: off=-40 | 1 | cgroup_task_free |
| loading | R2 is ptr_list_head invalid negative access: off=-64 | 1 | __clocksource_watchdog_kthread |
| loading | R2 is ptr_mq_inflight invalid variable offset: off=8, var_off=(0x0; 0x4) | 1 | blk_mq_check_in_driver |
| loading | R2 is ptr_net_device invalid variable offset: off=128, var_off=(0x0; 0x7fffffff8) | 1 | clean_xps_maps |
| loading | R2 is ptr_pci_dev invalid variable offset: off=1440, var_off=(0x0; 0x3fffffffc) | 1 | pci_restore_config_space_range |
| loading | R2 is ptr_pglist_data invalid variable offset: off=0, var_off=(0x0; 0x3ffffffffc0) | 1 | wakeup_kswapd |
| loading | R2 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0x7ffffffffc0) | 1 | has_managed_zone |
| loading | R2 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | put_pid |
| loading | R2 is ptr_pid invalid variable offset: off=8, var_off=(0x0; 0x1ffffffff0) | 1 | free_pid |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0x3ff8) | 1 | x86_setup_perfctr |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | lnl_latency_data |
| loading | R2 is ptr_pool_workqueue invalid variable offset: off=28, var_off=(0x0; 0x3c) | 1 | pwq_dec_nr_in_flight |
| loading | R2 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_next_pushable_dl_task |
| loading | R2 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_resize |
| loading | R2 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0xffffffff) | 1 | __hvc_poll |
| loading | R2 must be referenced or trusted | 1 | __d_lookup_rcu |
| loading | R2 pointer &= pointer prohibited | 1 | sock_hash_update_common |
| loading | R2 pointer += pointer prohibited | 1 | get_dirent_tail |
| loading | R2 pointer arithmetic on percpu_untrusted_ptr_or_null_ prohibited, null-check it first | 1 | trace_user_fault_destroy |
| loading | R2 pointer arithmetic on user_untrusted_ptr_or_null_ prohibited, null-check it first | 1 | ext4_getfsmap_format |
| loading | R2 tried to subtract pointer from scalar | 1 | sched_init_dl_servers |
| loading | R3 bitwise operator &= on pointer prohibited | 1 | array_map_mmap |
| loading | R3 invalid mem access 'trusted_ptr_or_null_' | 1 | __perf_tp_event_target_task |
| loading | R3 is ptr_acpi_generic_state invalid variable offset: off=16, var_off=(0x0; 0x38) | 1 | acpi_ds_result_pop |
| loading | R3 is ptr_bpf_bloom_filter invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_peek_elem |
| loading | R3 is ptr_bpf_func_info invalid variable offset: off=4, var_off=(0x0; 0x7fffffff8) | 1 | bpf_verifier_subprog_name |
| loading | R3 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=16, var_off=(0x0; 0xffffffff8) | 1 | find_kfunc_desc_btf |
| loading | R3 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_add_kfunc_desc |
| loading | R3 is ptr_bpf_mprog_entry invalid variable offset: off=0, var_off=(0x0; 0x1f8) | 1 | bpf_mprog_attach |
| loading | R3 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x3fffffff8) | 1 | widen_imprecise_scalars |
| loading | R3 is ptr_btf_id_dtor_kfunc_tab invalid variable offset: off=0, var_off=(0x4; 0x3fffffff8) | 1 | btf_find_dtor_kfunc |
| loading | R3 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | btf_resolve |
| loading | R3 is ptr_cpuinfo_x86 invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | check_cpufeature_deps |
| loading | R3 is ptr_cpumask_t invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | cacheinfo_cpu_pre_down |
| loading | R3 is ptr_device invalid negative access: off=-376 | 1 | acpi_device_set_power |
| loading | R3 is ptr_device_driver invalid negative access: off=-8 | 1 | acpi_notify_device |
| loading | R3 is ptr_dma_block invalid variable offset: off=0, var_off=(0x0; 0xfffffff8) | 1 | dma_pool_free |
| loading | R3 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffc0) | 1 | module_finalize |
| loading | R3 is ptr_fwnode_handle invalid negative access: off=-8 | 1 | pci_acpi_program_hp_params |
| loading | R3 is ptr_hlist_node invalid negative access: off=-216 | 1 | bio_cpu_dead |
| loading | R3 is ptr_inode invalid negative access: off=-218 | 1 | ext4_ext_check_inode |
| loading | R3 is ptr_inode invalid negative access: off=-24 | 1 | ovl_set_redirect |
| loading | R3 is ptr_inode invalid negative access: off=-648 | 1 | __folio_start_writeback |
| loading | R3 is ptr_inode invalid negative access: off=-8 | 1 | ovl_set_impure |
| loading | R3 is ptr_insn invalid variable offset: off=8, var_off=(0x0; 0xff) | 1 | insn_is_nop |
| loading | R3 is ptr_list_head invalid negative access: off=-232 | 1 | srcu_init |
| loading | R3 is ptr_list_head invalid negative access: off=-32 | 1 | update_cond_flag |
| loading | R3 is ptr_list_head invalid negative access: off=-56 | 1 | sched_rq_cmp |
| loading | R3 is ptr_netlink_policy_dump_state invalid variable offset: off=16, var_off=(0x0; 0xffffffff0) | 1 | netlink_policy_dump_write |
| loading | R3 is ptr_pci_dev invalid negative access: off=-8 | 1 | acpi_pci_config_space_access |
| loading | R3 is ptr_pci_dev invalid variable offset: off=24, var_off=(0x10; 0x7c0) | 1 | pci_ea_init |
| loading | R3 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 1 | adjust_managed_page_count |
| loading | R3 is ptr_pmu invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 1 | get_data_src |
| loading | R3 is ptr_rule_generation invalid variable offset: off=288, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_task_table |
| loading | R3 is ptr_rule_generation invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_operations |
| loading | R3 is ptr_slab_sheaf invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | kmem_cache_alloc_from_sheaf_noprof |
| loading | R3 is ptr_task_struct invalid variable offset: off=0, var_off=(0x580; 0x78) | 1 | posix_cpu_timer_set |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff) | 1 | tty_prepare_flip_string |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0x1ffffffff) | 1 | uart_insert_char |
| loading | R3 is ptr_ubuf_info invalid negative access: off=-16 | 1 | msg_zerocopy_put_abort |
| loading | R3 is ptr_watchdog_cpu_data invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | watchdog_check_skew |
| loading | R3 is ptr_writeback_control invalid variable offset: off=48, var_off=(0x0; 0x7f8) | 1 | writeback_iter |
| loading | R3 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_del_exclusive |
| loading | R3 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xffffffff8) | 1 | xas_get_mark |
| loading | R3 is ptr_zone invalid variable offset: off=256, var_off=(0x0; 0x3ffffffff8) | 1 | try_to_claim_block |
| loading | R3 pointer += pointer prohibited | 1 | resume_singlestep |
| loading | R3 pointer \|= pointer prohibited | 1 | print_unknown_bootoptions |
| loading | R3 unbounded memory access, use 'var &= const' or 'if (var < const)' | 1 | bpf_probe_read_kernel |
| loading | R4 32-bit pointer arithmetic prohibited | 1 | mas_wr_walk_descend |
| loading | R4 is ptr_acpi_device invalid variable offset: off=256, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_dev_pm_explicit_set |
| loading | R4 is ptr_btf_record invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff0) | 1 | btf_record_find |
| loading | R4 is ptr_device_driver invalid negative access: off=-96 | 1 | match_id |
| loading | R4 is ptr_ext4_group_info invalid variable offset: off=88, var_off=(0x0; 0x7fc) | 1 | mb_set_largest_free_order |
| loading | R4 is ptr_inode invalid negative access: off=-144 | 1 | __ext4_find_entry |
| loading | R4 is ptr_inode invalid negative access: off=-224 | 1 | swap_inode_data |
| loading | R4 is ptr_inode invalid negative access: off=-648 | 1 | force_page_cache_ra |
| loading | R4 is ptr_list_head invalid negative access: off=-16 | 1 | alternatives_text_reserved |
| loading | R4 is ptr_list_head invalid negative access: off=-32 | 1 | eth_gro_complete |
| loading | R4 is ptr_rb_node invalid negative access: off=-104 | 1 | elv_rb_add |
| loading | R4 is ptr_rb_node invalid negative access: off=-16 | 1 | ns_cmp_unified |
| loading | R4 is ptr_rb_node invalid negative access: off=-56 | 1 | ns_cmp |
| loading | R4 is ptr_rb_node invalid negative access: off=-96 | 1 | ns_cmp_owner |
| loading | R4 is ptr_rule_generation invalid variable offset: off=552, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_bind_view |
| loading | R4 is ptr_sem_array invalid variable offset: off=256, var_off=(0x0; 0x3fffc0) | 1 | do_smart_wakeup_zero |
| loading | R4 is ptr_sk_buff invalid variable offset: off=0, var_off=(0x4c; 0x2) | 1 | ipv6_gro_receive |
| loading | R4 is ptr_sock invalid variable offset: off=64, var_off=(0x0; 0x1ffffff8) | 1 | sock_enable_timestamp |
| loading | R4 is ptr_timer_base invalid variable offset: off=112, var_off=(0x0; 0x7fffffff8) | 1 | enqueue_timer |
| loading | R4 is ptr_trace_iterator invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | print_trace_fmt |
| loading | R4 is ptr_xa_node invalid variable offset: off=48, var_off=(0x0; 0x1f8) | 1 | next_uptodate_folio |
| loading | R4 pointer arithmetic with >>= operator prohibited | 1 | arp_hash |
| loading | R5 bitwise operator \|= on pointer prohibited | 1 | ovl_set_protattr |
| loading | R5 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | napi_skb_cache_get_bulk |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=340, var_off=(0x0; 0xfffffffff8) | 1 | bpf_jit_find_kfunc_model |
| loading | R5 is ptr_bpf_liveness invalid variable offset: off=2048, var_off=(0x0; 0x7fffffff8) | 1 | bpf_stack_slot_alive |
| loading | R5 is ptr_bpf_verifier_log invalid variable offset: off=36, var_off=(0x0; 0x3ff) | 1 | bpf_verifier_vlog |
| loading | R5 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | check_resource_leak |
| loading | R5 is ptr_btf_type invalid variable offset: off=0, var_off=(0x0; 0xffffc) | 1 | btf_datasec_resolve |
| loading | R5 is ptr_bts_buffer invalid variable offset: off=80, var_off=(0x0; 0x1fffffffe0) | 1 | bts_buffer_reset |
| loading | R5 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ff8) | 1 | x86_match_cpu |
| loading | R5 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0xffffff8) | 1 | css_rstat_updated |
| loading | R5 is ptr_inode invalid negative access: off=-640 | 1 | blkdev_uring_cmd |
| loading | R5 is ptr_inode invalid negative access: off=-656 | 1 | blkdev_read_iter |
| loading | R5 is ptr_inode invalid negative access: off=-88 | 1 | shmem_swap_usage |
| loading | R5 is ptr_mrrm_mem_range_entry invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | acpi_parse_mrrm |
| loading | R5 is ptr_rb_node invalid negative access: off=-16 | 1 | insert_vmap_area_augment |
| loading | R5 is ptr_ucounts invalid variable offset: off=120, var_off=(0x0; 0x7fffffff8) | 1 | is_rlimit_overlimit |
| loading | R5 is ptr_ucounts invalid variable offset: off=56, var_off=(0x0; 0x7fffffff8) | 1 | dec_ucount |
| loading | R5 pointer arithmetic on untrusted_btf_func_or_null prohibited, null-check it first | 1 | bpf_arch_poke_desc_update |
| loading | R5 unbounded memory access, make sure to bounds check any such access | 1 | install_unbound_pwq |
| loading | R6 !read_ok | 1 | futex_wake_op |
| loading | R6 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | perf_kprobe_init |
| loading | R6 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x144f0; 0x8) | 1 | core_pmu_enable_all |
| loading | R6 is ptr_arg_track invalid variable offset: off=8, var_off=(0x0; 0x1fffffffe) | 1 | fill_from_stack |
| loading | R6 is ptr_bio invalid negative access: off=-64 | 1 | blkdev_bio_end_io_async |
| loading | R6 is ptr_bpf_verifier_env invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 1 | bpf_compute_subprog_arg_access |
| loading | R6 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | check_stack_write |
| loading | R6 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 1 | btf_struct_walk |
| loading | R6 is ptr_callback_head invalid negative access: off=-104 | 1 | kernfs_free_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-136 | 1 | __d_free_external |
| loading | R6 is ptr_callback_head invalid negative access: off=-20 | 1 | __xdp_mem_allocator_rcu_free |
| loading | R6 is ptr_callback_head invalid negative access: off=-24 | 1 | blk_mq_free_tags_callback |
| loading | R6 is ptr_callback_head invalid negative access: off=-256 | 1 | deferred_put_nlk_sk |
| loading | R6 is ptr_callback_head invalid negative access: off=-312 | 1 | in_dev_free_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-48 | 1 | blk_stat_free_callback_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-72 | 1 | __bpf_prog_put_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-88 | 1 | __free_by_rcu |
| loading | R6 is ptr_device invalid negative access: off=-19 | 1 | pci_acpi_cleanup |
| loading | R6 is ptr_device invalid negative access: off=-40 | 1 | acpi_device_probe |
| loading | R6 is ptr_dir_context invalid negative access: off=-16 | 1 | ovl_fill_real |
| loading | R6 is ptr_fwnode_handle invalid negative access: off=-16 | 1 | acpi_fwnode_get_name |
| loading | R6 is ptr_fwnode_handle invalid negative access: off=-8 | 1 | pnpacpi_disable_resources |
| loading | R6 is ptr_hrtimer invalid negative access: off=-200 | 1 | perf_swevent_hrtimer |
| loading | R6 is ptr_hrtimer invalid negative access: off=-56 | 1 | perf_mux_hrtimer_handler |
| loading | R6 is ptr_inode invalid negative access: off=-108 | 1 | shmem_setattr |
| loading | R6 is ptr_inode invalid negative access: off=-168 | 1 | ext4_ext_swap_inode_data |
| loading | R6 is ptr_inode invalid negative access: off=-24 | 1 | ovl_inode_init |
| loading | R6 is ptr_inode invalid negative access: off=-32 | 1 | proc_sys_make_inode |
| loading | R6 is ptr_inode invalid negative access: off=-632 | 1 | bdev_free_inode |
| loading | R6 is ptr_inode invalid negative access: off=-648 | 1 | inode_io_list_del |
| loading | R6 is ptr_key_vector invalid negative access: off=-32 | 1 | tnode_free |
| loading | R6 is ptr_key_vector invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | fib_trie_get_next |
| loading | R6 is ptr_kobject invalid negative access: off=-152 | 1 | blk_mq_hw_sysfs_release |
| loading | R6 is ptr_kthread_work invalid negative access: off=-264 | 1 | pwq_release_workfn |
| loading | R6 is ptr_list_head invalid negative access: off=-32 | 1 | css_set_move_task |
| loading | R6 is ptr_list_head invalid negative access: off=-352 | 1 | dev_deactivate_many |
| loading | R6 is ptr_list_head invalid negative access: off=-8 | 1 | swake_up_locked |
| loading | R6 is ptr_loop_cmd invalid negative access: off=-184 | 1 | lo_rw_aio |
| loading | R6 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | __page_pool_alloc_netmems_slow |
| loading | R6 is ptr_rb_node invalid negative access: off=-568 | 1 | bpf_ksym_find |
| loading | R6 is ptr_scatterlist invalid variable offset: off=-32, var_off=(0x0; 0xfffffffe0) | 1 | skb_to_sgvec |
| loading | R6 is ptr_sched_entity invalid negative access: off=-108 | 1 | requeue_delayed_entity |
| loading | R6 is ptr_sem_array invalid variable offset: off=0, var_off=(0x38; 0x7fffc0) | 1 | do_smart_update |
| loading | R6 is ptr_sigqueue invalid negative access: off=-88 | 1 | posixtimer_sig_ignore |
| loading | R6 is ptr_timer_list invalid negative access: off=-264 | 1 | serial8250_backup_timeout |
| loading | R6 is ptr_timer_list invalid negative access: off=-47 | 1 | est_timer |
| loading | R6 is ptr_timer_list invalid negative access: off=-528 | 1 | wake_oom_reaper |
| loading | R6 is ptr_timer_list invalid negative access: off=-56 | 1 | reqsk_timer_handler |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-16 | 1 | wake_page_function |
| loading | R6 is ptr_wait_queue_entry invalid negative access: off=-8 | 1 | aio_poll_wake |
| loading | R6 is ptr_wake_q_node invalid negative access: off=-1752 | 1 | wake_up_q |
| loading | R6 is ptr_work_struct invalid negative access: off=-112 | 1 | virtnet_config_changed_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-1304 | 1 | update_super_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-24 | 1 | acpi_os_map_remove |
| loading | R6 is ptr_work_struct invalid negative access: off=-280 | 1 | __cpu_map_entry_free |
| loading | R6 is ptr_work_struct invalid negative access: off=-392 | 1 | wb_workfn |
| loading | R6 is ptr_work_struct invalid negative access: off=-40 | 1 | destroy_super_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-848 | 1 | bpf_prog_free_deferred |
| loading | R6 is ptr_work_struct invalid negative access: off=-96 | 1 | css_release_work_fn |
| loading | R6 pointer arithmetic on percpu_mem_or_null prohibited, null-check it first | 1 | snmp_fold_field |
| loading | R7 bitwise operator &= on pointer prohibited | 1 | __page_pool_alloc_page_order |
| loading | R7 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | __cpa_process_fault |
| loading | R7 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | intel_pmu_disable_event_ext |
| loading | R7 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x144f0; 0x8) | 1 | core_guest_get_msrs |
| loading | R7 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_fixup_kfunc_call |
| loading | R7 is ptr_callback_head invalid negative access: off=-632 | 1 | __sk_destruct |
| loading | R7 is ptr_device invalid negative access: off=-100 | 1 | pci_uevent |
| loading | R7 is ptr_device invalid negative access: off=-11 | 1 | virtio_dev_remove |
| loading | R7 is ptr_device invalid negative access: off=-144 | 1 | msi_bus_store |
| loading | R7 is ptr_device invalid negative access: off=-152 | 1 | pci_acpi_setup |
| loading | R7 is ptr_device invalid negative access: off=-4 | 1 | quirk_intel_mch |
| loading | R7 is ptr_device_driver invalid negative access: off=-40 | 1 | platform_probe |
| loading | R7 is ptr_device_driver invalid negative access: off=-8 | 1 | acpi_device_remove |
| loading | R7 is ptr_device_driver invalid negative access: off=-96 | 1 | new_id_store |
| loading | R7 is ptr_hlist_node invalid negative access: off=-104 | 1 | find_positive_dentry |
| loading | R7 is ptr_hlist_nulls_node invalid negative access: off=-24 | 1 | inet_lhash2_lookup |
| loading | R7 is ptr_hrtimer_cpu_base invalid variable offset: off=0, var_off=(0x20; 0xc0) | 1 | __hrtimer_run_queues |
| loading | R7 is ptr_inode invalid negative access: off=-104 | 1 | shmem_evict_inode |
| loading | R7 is ptr_inode invalid negative access: off=-16 | 1 | proc_sys_evict_inode |
| loading | R7 is ptr_inode invalid negative access: off=-218 | 1 | ext4_find_extent |
| loading | R7 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_set_redirect |
| loading | R7 is ptr_inode invalid negative access: off=-56 | 1 | proc_map_files_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-88 | 1 | shmem_getattr |
| loading | R7 is ptr_inode invalid negative access: off=-96 | 1 | shmem_recalc_inode |
| loading | R7 is ptr_irq_work invalid negative access: off=-192 | 1 | perf_pending_disable |
| loading | R7 is ptr_irq_work invalid negative access: off=-24 | 1 | perf_pending_irq |
| loading | R7 is ptr_irq_work invalid negative access: off=-320 | 1 | rcu_iw_handler |
| loading | R7 is ptr_list_head invalid negative access: off=-1016 | 1 | __linkwatch_run_queue |
| loading | R7 is ptr_list_head invalid negative access: off=-136 | 1 | propagate_umount |
| loading | R7 is ptr_list_head invalid negative access: off=-168 | 1 | __disable_trace_kprobe |
| loading | R7 is ptr_list_head invalid negative access: off=-24 | 1 | shmem_unuse |
| loading | R7 is ptr_list_head invalid negative access: off=-32 | 1 | gre_gro_receive |
| loading | R7 is ptr_list_head invalid negative access: off=-4 | 1 | netdev_nl_napi_dump_one |
| loading | R7 is ptr_list_head invalid negative access: off=-424 | 1 | blk_mq_alloc_sched_ctx_batch |
| loading | R7 is ptr_list_head invalid negative access: off=-64 | 1 | clockevents_suspend |
| loading | R7 is ptr_napi_struct invalid negative access: off=-704 | 1 | virtnet_poll_tx |
| loading | R7 is ptr_range invalid variable offset: off=0, var_off=(0xf; 0x7fffffff0) | 1 | add_range_with_merge |
| loading | R7 is ptr_rt_rq invalid negative access: off=-384 | 1 | enqueue_top_rt_rq |
| loading | R7 is ptr_sock_reuseport invalid variable offset: off=48, var_off=(0x0; 0x7fff8) | 1 | reuseport_select_sock_by_hash |
| loading | R7 is ptr_work_struct invalid negative access: off=-488 | 1 | release_one_tty |
| loading | R7 is ptr_work_struct invalid negative access: off=-8 | 1 | cgroup_pidlist_destroy_work_fn |
| loading | R7 pointer arithmetic on percpu_ptr_or_null_ prohibited, null-check it first | 1 | rcu_tasks_postscan |
| loading | R7 pointer arithmetic on user_untrusted_ptr_or_null_ prohibited, null-check it first | 1 | fiemap_fill_next_extent |
| loading | R8 is ptr_ invalid negative access: off=-8 | 1 | ext4_find_shared |
| loading | R8 is ptr___percpu_layout invalid variable offset: off=1320, var_off=(0x144f0; 0x8) | 1 | intel_pmu_late_setup |
| loading | R8 is ptr_btf_decl_tag_index invalid variable offset: off=8, var_off=(0x0; 0x7fffffff0) | 1 | btf_find_next_decl_tag |
| loading | R8 is ptr_btf_kfunc_set_tab invalid variable offset: off=368, var_off=(0x0; 0x7f8) | 1 | __btf_kfunc_is_allowed |
| loading | R8 is ptr_callback_head invalid negative access: off=-32 | 1 | rcu_sync_func |
| loading | R8 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __group_cpus_evenly |
| loading | R8 is ptr_ctl_table_set invalid negative access: off=-376 | 1 | net_ctl_set_ownership |
| loading | R8 is ptr_device invalid negative access: off=-376 | 1 | acpi_device_get_power |
| loading | R8 is ptr_device_driver invalid negative access: off=-88 | 1 | pci_device_probe |
| loading | R8 is ptr_fnhe_hash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | find_exception |
| loading | R8 is ptr_func_instance invalid variable offset: off=40, var_off=(0x0; 0x7fffffff8) | 1 | alloc_frame_masks |
| loading | R8 is ptr_hlist_node invalid negative access: off=-8 | 1 | propagate_mount_busy |
| loading | R8 is ptr_hrtimer invalid negative access: off=-84 | 1 | inactive_task_timer |
| loading | R8 is ptr_inode invalid negative access: off=-218 | 1 | finish_range |
| loading | R8 is ptr_inode invalid negative access: off=-608 | 1 | bdev_alloc |
| loading | R8 is ptr_inode invalid negative access: off=-648 | 1 | folio_clear_dirty_for_io |
| loading | R8 is ptr_inode invalid negative access: off=-656 | 1 | blkdev_write_iter |
| loading | R8 is ptr_list_head invalid negative access: off=-1136 | 1 | exit_ptrace |
| loading | R8 is ptr_list_head invalid negative access: off=-32 | 1 | move_expired_inodes |
| loading | R8 is ptr_list_head invalid negative access: off=-56 | 1 | blk_mq_dispatch_rq_list |
| loading | R8 is ptr_list_head invalid negative access: off=-560 | 1 | __wakeup_flusher_threads_bdi |
| loading | R8 is ptr_list_head invalid negative access: off=-88 | 1 | __has_locked_children |
| loading | R8 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_set_tc_queue |
| loading | R8 is ptr_poll_table_entry invalid negative access: off=-8 | 1 | poll_freewait |
| loading | R8 is ptr_rb_node invalid negative access: off=-16 | 1 | insert_vmap_area |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-412 | 1 | task_non_contending |
| loading | R8 is ptr_scm_fp_list invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | __scm_destroy |
| loading | R8 is ptr_timer_list invalid negative access: off=-16 | 1 | kthread_delayed_work_timer_fn |
| loading | R8 is ptr_vfsmount invalid negative access: off=-16 | 1 | follow_up |
| loading | R8 pointer arithmetic on percpu_ptr_or_null_ prohibited, null-check it first | 1 | __show_mem |
| loading | R8 pointer arithmetic with >>= operator prohibited | 1 | __bpf_offload_dev_netdev_unregister |
| loading | R9 invalid mem access 'btf_func' | 1 | tcp_write_queue_purge |
| loading | R9 invalid mem access 'trusted_ptr_or_null_' | 1 | bpf_jit_subprogs |
| loading | R9 is ptr_Qdisc invalid variable offset: off=512, var_off=(0x0; 0xffc0) | 1 | pfifo_fast_enqueue |
| loading | R9 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x144f0; 0x8) | 1 | x86_pmu_disable_all |
| loading | R9 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | try_match_pkt_pointers |
| loading | R9 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | cpuhp_kick_ap |
| loading | R9 is ptr_device invalid negative access: off=-152 | 1 | __resource_resize_store |
| loading | R9 is ptr_device invalid negative access: off=-24 | 1 | __pci_write_msi_msg |
| loading | R9 is ptr_ext4_super_block invalid variable offset: off=0, var_off=(0x200; 0x7f) | 1 | ext4_sb_setparams |
| loading | R9 is ptr_gro_node invalid variable offset: off=0, var_off=(0x0; 0xf8) | 1 | dev_gro_receive |
| loading | R9 is ptr_gro_node invalid variable offset: off=16, var_off=(0x0; 0x18) | 1 | __gro_flush |
| loading | R9 is ptr_hlist_node invalid negative access: off=-104 | 1 | find_next_child |
| loading | R9 is ptr_inode invalid negative access: off=-144 | 1 | ext4_get_inode_usage |
| loading | R9 is ptr_inode invalid negative access: off=-218 | 1 | ext4_ext_remove_space |
| loading | R9 is ptr_inode invalid negative access: off=-648 | 1 | __folio_end_writeback |
| loading | R9 is ptr_inode invalid negative access: off=-72 | 1 | proc_task_getattr |
| loading | R9 is ptr_list_head invalid negative access: off=-136 | 1 | wq_adjust_max_active |
| loading | R9 is ptr_list_head invalid negative access: off=-168 | 1 | __writeback_inodes_wb |
| loading | R9 is ptr_list_head invalid negative access: off=-24 | 1 | __netdev_walk_all_upper_dev |
| loading | R9 is ptr_list_head invalid negative access: off=-32 | 1 | netif_set_threaded |
| loading | R9 is ptr_list_head invalid negative access: off=-56 | 1 | deliver_ptype_list_skb |
| loading | R9 is ptr_list_head invalid negative access: off=-64 | 1 | clocksource_watchdog |
| loading | R9 is ptr_range invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | clean_sort_range |
| loading | R9 is ptr_work_struct invalid negative access: off=-128 | 1 | css_free_rwork_fn |
| loading | R9 is ptr_work_struct invalid negative access: off=-696 | 1 | virtnet_rx_dim_work |
| loading | R9 pointer &= pointer prohibited | 1 | sock_map_update_common |
| loading | R9 pointer += pointer prohibited | 1 | kernfs_fop_release |
| loading | access beyond struct (anon) at off 4 size 8 | 1 | msi_domain_insert_msi_desc |
| loading | access beyond struct __btf_global_storage_2498 at off 7 size 1 | 1 | parse_pci |
| loading | access beyond struct __btf_global_storage_2504 at off 18 size 1 | 1 | ovl_must_copy_xattr |
| loading | access beyond struct __btf_global_storage_2522 at off 29 size 1 | 1 | sysctl_is_alias |
| loading | access beyond struct __btf_global_storage_2553 at off 2 size 1 | 1 | acpi_device_override_status |
| loading | access beyond struct __kernel_sockaddr_storage at off 128 size 1 | 1 | netif_set_mac_address |
| loading | access beyond struct acpi_address64_attribute at off 33 size 8 | 1 | pnpacpi_parse_ext_address_option |
| loading | access beyond struct acpi_platform_list at off 56 size 1 | 1 | acpi_match_platform_list |
| loading | access beyond struct acpi_predefined_info at off 7 size 1 | 1 | acpi_ns_check_package |
| loading | access beyond struct acpi_resource_vendor_typed at off 17 size 4 | 1 | acpi_pci_link_check_current |
| loading | access beyond struct acpi_rsconvert_info at off 5 size 1 | 1 | acpi_rs_convert_aml_to_resource |
| loading | access beyond struct acpi_table_desc at off 40 size 8 | 1 | acpi_put_table |
| loading | access beyond struct acpi_table_desc at off 52 size 4 | 1 | acpi_get_table |
| loading | access beyond struct acpi_table_header at off 36 size 1 | 1 | acpi_tb_create_local_fadt |
| loading | access beyond struct acpi_table_madt at off 45 size 1 | 1 | map_madt_entry |
| loading | access beyond struct acpi_table_madt at off 52 size 4 | 1 | acpi_get_ioapic_id |
| loading | access beyond struct acpi_walk_state at off 1128 size 8 | 1 | acpi_ds_clear_operands |
| loading | access beyond struct attribute at off 16 size 2 | 1 | ext4_attr_store |
| loading | access beyond struct auxiliary_device_id at off 48 size 1 | 1 | auxiliary_match_id |
| loading | access beyond struct block_device at off 720 size 8 | 1 | set_init_blocksize |
| loading | access beyond struct boot_e820_entry at off 20 size 8 | 1 | append_e820_table |
| loading | access beyond struct bpf_core_ctx at off 160 size 8 | 1 | bpf_core_find_cands |
| loading | access beyond struct bpf_idmap at off 132044 size 4 | 1 | check_ids |
| loading | access beyond struct bpf_insn at off 9 size 1 | 1 | detect_insn_reg_usage |
| loading | access beyond struct bpf_insn_array at off 340 size 4 | 1 | bpf_insn_array_ready |
| loading | access beyond struct bpf_lru_node at off 24 size 4 | 1 | htab_lru_map_delete_node |
| loading | access beyond struct bpf_map at off 344 size 8 | 1 | sock_map_prog_link_lookup |
| loading | access beyond struct bpf_map at off 400 size 4 | 1 | sock_hash_mem_usage |
| loading | access beyond struct bpf_map at off 824 size 4 | 1 | htab_map_free |
| loading | access beyond struct bpf_operations_set at off 40 size 8 | 1 | bpf_operations_set_same |
| loading | access beyond struct bpf_prog at off 1144 size 8 | 1 | aot_function_name |
| loading | access beyond struct bpf_prog at off 96 size 2 | 1 | bpf_prepare_filter |
| loading | access beyond struct bpf_reg_state at off 632 size 8 | 1 | check_bpf_snprintf_call |
| loading | access beyond struct bpf_stack_map at off 344 size 8 | 1 | stack_map_get_next_key |
| loading | access beyond struct bpf_struct_ops_arg_info at off 16 size 8 | 1 | bpf_struct_ops_desc_release |
| loading | access beyond struct bpf_verifier_state at off 232 size 1 | 1 | bpf_mark_all_scalars_precise |
| loading | access beyond struct btf_mod_pair at off 16 size 8 | 1 | __bpf_free_used_btfs |
| loading | access beyond struct btf_show at off 200 size 4 | 1 | btf_snprintf_show |
| loading | access beyond struct btf_type at off 20 size 4 | 1 | __btf_resolve_size |
| loading | access beyond struct callback_head at off 176 size 8 | 1 | delayed_free_pidns |
| loading | access beyond struct callback_head at off 40 size 4 | 1 | rcu_free_wq |
| loading | access beyond struct callback_head at off 40 size 8 | 1 | free_ei_rcu |
| loading | access beyond struct callback_head at off 56 size 8 | 1 | rcu_barrier_tasks_generic_cb |
| loading | access beyond struct callback_head at off 60 size 4 | 1 | bpf_async_cb_rcu_tasks_trace_free |
| loading | access beyond struct callback_head at off 64 size 8 | 1 | srcu_barrier_cb |
| loading | access beyond struct cfs_rq at off 2108 size 2 | 1 | update_curr |
| loading | access beyond struct cgroup_subsys_state at off 248 size 4 | 1 | cgroup_is_valid_domain |
| loading | access beyond struct class at off 112 size 8 | 1 | transport_remove_classdev |
| loading | access beyond struct constant_table at off 16 size 8 | 1 | lookup_constant |
| loading | access beyond struct cpumask at off 8 size 8 | 1 | bpf_cpumask_full |
| loading | access beyond struct cpupri at off 1624 size 8 | 1 | cpupri_find_fitness |
| loading | access beyond struct ctl_table_set at off 144 size 8 | 1 | pid_table_root_set_ownership |
| loading | access beyond struct dentry at off 336 size 4 | 1 | ext4_set_resv_clusters |
| loading | access beyond struct device at off 1260 size 2 | 1 | irq_show |
| loading | access beyond struct device at off 1336 size 8 | 1 | pci_release_dev |
| loading | access beyond struct device at off 488 size 8 | 1 | virtio_dev_probe |
| loading | access beyond struct device at off 552 size 8 | 1 | pci_assign_irq |
| loading | access beyond struct device at off 576 size 8 | 1 | pnp_device_remove |
| loading | access beyond struct device at off 600 size 2 | 1 | pci_xeon_x2_bifurc_quirk |
| loading | access beyond struct device at off 616 size 8 | 1 | __uart_read_properties |
| loading | access beyond struct dir_context at off 44 size 4 | 1 | filldir_one |
| loading | access beyond struct dir_context at off 88 size 4 | 1 | ovl_fill_plain |
| loading | access beyond struct dir_context at off 92 size 4 | 1 | ovl_fill_merge |
| loading | access beyond struct dx_frame at off 24 size 8 | 1 | dx_release |
| loading | access beyond struct dyn_event at off 224 size 8 | 1 | trace_kprobe_release |
| loading | access beyond struct equiv_cpu_entry at off 16 size 4 | 1 | find_equiv_id |
| loading | access beyond struct ext4_ext_path at off 88 size 8 | 1 | ext4_ext_drop_refs |
| loading | access beyond struct extra_reg at off 36 size 4 | 1 | intel_pmu_check_extra_regs |
| loading | access beyond struct fib_nh_common at off 100 size 4 | 1 | fib_result_prefsrc |
| loading | access beyond struct file at off 176 size 8 | 1 | perf_addr_filter_vma_adjust |
| loading | access beyond struct fs_parameter_spec at off 32 size 8 | 1 | __fs_parse |
| loading | access beyond struct fwnode_handle at off 136 size 8 | 1 | acpi_quirk_skip_serdev_enumeration |
| loading | access beyond struct fwnode_handle at off 216 size 4 | 1 | acpi_pci_get_power_state |
| loading | access beyond struct fwnode_handle at off 432 size 1 | 1 | acpi_pci_need_resume |
| loading | access beyond struct fwnode_handle at off 536 size 8 | 1 | acpi_get_next_subnode |
| loading | access beyond struct fwnode_handle at off 64 size 8 | 1 | acpi_node_get_parent |
| loading | access beyond struct genl_ops at off 92 size 1 | 1 | genl_get_cmd |
| loading | access beyond struct hlist_node at off 16 size 8 | 1 | fib_select_path |
| loading | access beyond struct hlist_node at off 25 size 1 | 1 | fib_table_dump |
| loading | access beyond struct hlist_node at off 28 size 4 | 1 | fib_notify_alias_delete |
| loading | access beyond struct hlist_node at off 32 size 4 | 1 | posix_timer_add_at |
| loading | access beyond struct hlist_node at off 69 size 1 | 1 | fib_find_info |
| loading | access beyond struct hrtimer at off 168 size 8 | 1 | serial8250_em485_handle_start_tx |
| loading | access beyond struct hrtimer at off 80 size 8 | 1 | hrtimer_wakeup |
| loading | access beyond struct hrtimer at off 88 size 4 | 1 | alarmtimer_fired |
| loading | access beyond struct hrtimer at off 88 size 8 | 1 | serial8250_em485_handle_stop_tx |
| loading | access beyond struct inet_timewait_sock at off 200 size 4 | 1 | tcp_timewait_state_process |
| loading | access beyond struct inode at off 528 size 8 | 1 | set_tracefs_inode_owner |
| loading | access beyond struct inode at off 560 size 4 | 1 | ext4_discard_preallocations |
| loading | access beyond struct inode at off 624 size 4 | 1 | ext4_es_free_extent |
| loading | access beyond struct inode at off 656 size 8 | 1 | __insert_pending |
| loading | access beyond struct inode at off 668 size 2 | 1 | ext4_update_inline_data |
| loading | access beyond struct inode at off 728 size 4 | 1 | ext4_fc_track_template |
| loading | access beyond struct irq_affinity_notify at off 64 size 8 | 1 | netif_napi_irq_notify |
| loading | access beyond struct irq_common_data at off 112 size 8 | 1 | irq_do_set_affinity |
| loading | access beyond struct irq_common_data at off 140 size 4 | 1 | ack_bad |
| loading | access beyond struct irq_work at off 48 size 1 | 1 | do_bpf_send_signal |
| loading | access beyond struct kernel_param at off 56 size 8 | 1 | module_destroy_params |
| loading | access beyond struct kobject at off 192 size 8 | 1 | software_node_release |
| loading | access beyond struct kobject at off 416 size 8 | 1 | dev_uevent_name |
| loading | access beyond struct kobject at off 72 size 8 | 1 | rx_queue_release |
| loading | access beyond struct lbr_entry at off 32 size 8 | 1 | intel_pmu_store_lbr |
| loading | access beyond struct linux_binprm at off 408 size 1 | 1 | load_script |
| loading | access beyond struct list_head at off 100 size 4 | 1 | irqrouter_resume |
| loading | access beyond struct list_head at off 106 size 1 | 1 | iomap_ioend_try_merge |
| loading | access beyond struct list_head at off 1113 size 1 | 1 | netdev_rx_mode_work |
| loading | access beyond struct list_head at off 112 size 8 | 1 | detach_dying_workers |
| loading | access beyond struct list_head at off 120 size 8 | 1 | pnp_range_reserved |
| loading | access beyond struct list_head at off 136 size 8 | 1 | time_out_leases |
| loading | access beyond struct list_head at off 1424 size 4 | 1 | pci_scan_child_bus_extend |
| loading | access beyond struct list_head at off 1430 size 2 | 1 | pci_slot_reset |
| loading | access beyond struct list_head at off 1440 size 8 | 1 | call_netdevice_register_net_notifiers |
| loading | access beyond struct list_head at off 160 size 1 | 1 | tracing_reset_all_online_cpus_unlocked |
| loading | access beyond struct list_head at off 192 size 8 | 1 | eth_gro_receive |
| loading | access beyond struct list_head at off 200 size 8 | 1 | pci_find_bus |
| loading | access beyond struct list_head at off 208 size 8 | 1 | find_symbol |
| loading | access beyond struct list_head at off 240 size 4 | 1 | workqueue_apply_unbound_cpumask |
| loading | access beyond struct list_head at off 272 size 8 | 1 | pci_assign_unassigned_resources |
| loading | access beyond struct list_head at off 31 size 1 | 1 | acpi_irq_penalty_init |
| loading | access beyond struct list_head at off 376 size 8 | 1 | intel_pmu_hw_config |
| loading | access beyond struct list_head at off 40 size 1 | 1 | netdev_run_todo |
| loading | access beyond struct list_head at off 40 size 4 | 1 | trace_event_get_offsets |
| loading | access beyond struct list_head at off 424 size 8 | 1 | unregister_netdevice_notifier |
| loading | access beyond struct list_head at off 48 size 1 | 1 | ovl_cleanup_whiteouts |
| loading | access beyond struct list_head at off 500 size 4 | 1 | __device_links_no_driver |
| loading | access beyond struct list_head at off 520 size 4 | 1 | __device_links_queue_sync_state |
| loading | access beyond struct list_head at off 636 size 4 | 1 | perf_adjust_freq_unthr_events |
| loading | access beyond struct list_head at off 64 size 4 | 1 | evict_inodes |
| loading | access beyond struct list_head at off 668 size 4 | 1 | exclusive_event_installable |
| loading | access beyond struct list_head at off 72 size 4 | 1 | locks_check_ctx_file_list |
| loading | access beyond struct list_head at off 72 size 8 | 1 | clocksource_resume |
| loading | access beyond struct list_head at off 76 size 1 | 1 | locks_dump_ctx_list |
| loading | access beyond struct list_head at off 80 size 8 | 1 | __iterate_supers |
| loading | access beyond struct list_head at off 82 size 1 | 1 | pcie_rootport_aspm_quirk |
| loading | access beyond struct llist_node at off 32 size 8 | 1 | cleanup_vm_area_work |
| loading | access beyond struct llist_node at off 8 size 4 | 1 | __smp_call_single_queue |
| loading | access beyond struct map_range at off 24 size 8 | 1 | split_mem_range |
| loading | access beyond struct map_range at off 40 size 4 | 1 | adjust_range_page_size_mask |
| loading | access beyond struct memblock_region at off 24 size 8 | 1 | memblock_overlaps_region |
| loading | access beyond struct mutex at off 24 size 8 | 1 | __ww_mutex_lock |
| loading | access beyond struct netdev_queue at off 200 size 8 | 1 | linkwatch_urgent_event |
| loading | access beyond struct netdev_queue at off 328 size 8 | 1 | dev_trans_start |
| loading | access beyond struct netdev_tc_txq at off 2 size 4 | 1 | tcp_newreno_mark_lost |
| loading | access beyond struct nla_policy at off 18 size 2 | 1 | nla_policy_len |
| loading | access beyond struct nlattr at off 4 size 8 | 1 | nla_memcmp |
| loading | access beyond struct nlmsghdr at off 18 size 2 | 1 | rtnl_valid_stats_req |
| loading | access beyond struct nlmsghdr at off 19 size 1 | 1 | nh_valid_get_del_req |
| loading | access beyond struct ns_common at off 288 size 8 | 1 | mntns_install |
| loading | access beyond struct ovl_fh at off 24 size 1 | 1 | ovl_verify_fh |
| loading | access beyond struct page at off 84 size 4 | 1 | free_tail_page_prepare |
| loading | access beyond struct percpu_ref at off 136 size 8 | 1 | free_ioctx_reqs |
| loading | access beyond struct pmu at off 1120 size 8 | 1 | intel_pmu_check_event_constraints_all |
| loading | access beyond struct pmu at off 1144 size 1 | 1 | intel_pmu_handle_irq |
| loading | access beyond struct pmu at off 344 size 4 | 1 | x86_pmu_del |
| loading | access beyond struct pmu at off 360 size 8 | 1 | intel_pmu_drain_pebs_icl |
| loading | access beyond struct pmu at off 368 size 8 | 1 | x86_pmu_hw_config |
| loading | access beyond struct poll_table_struct at off 16 size 8 | 1 | ep_ptable_queue_proc |
| loading | access beyond struct poll_table_struct at off 24 size 1 | 1 | aio_poll_queue_proc |
| loading | access beyond struct poll_table_struct at off 40 size 4 | 1 | __pollwait |
| loading | access beyond struct range at off 16 size 8 | 1 | subtract_range |
| loading | access beyond struct rb_node at off 32 size 8 | 1 | __enqueue_entity |
| loading | access beyond struct rb_node at off 40 size 8 | 1 | free_vmap_area_rb_augment_cb_rotate |
| loading | access beyond struct rb_root at off 16 size 8 | 1 | rtm_dump_walk_nexthops |
| loading | access beyond struct rb_root at off 28 size 4 | 1 | __es_tree_search |
| loading | access beyond struct request at off 264 size 8 | 1 | lo_complete_rq |
| loading | access beyond struct request at off 272 size 8 | 1 | virtblk_request_done |
| loading | access beyond struct request at off 280 size 8 | 1 | virtio_queue_rqs |
| loading | access beyond struct request at off 328 size 8 | 1 | loop_queue_rq |
| loading | access beyond struct request_sock at off 208 size 8 | 1 | tcp_v4_syn_recv_sock |
| loading | access beyond struct request_sock at off 216 size 8 | 1 | tcp_rtx_synack |
| loading | access beyond struct request_sock at off 260 size 4 | 1 | tcp_reqsk_send_challenge_ack |
| loading | access beyond struct request_sock at off 270 size 2 | 1 | tcp_v4_send_synack |
| loading | access beyond struct sbitmap_word at off 192 size 8 | 1 | sbitmap_any_bit_set |
| loading | access beyond struct sched_domain at off 168 size 8 | 1 | cpu_attach_domain |
| loading | access beyond struct sched_entity at off 640 size 4 | 1 | dequeue_entities |
| loading | access beyond struct seq_file at off 120 size 1 | 1 | proc_get_vma |
| loading | access beyond struct sk_buff at off 416 size 4 | 1 | skb_clone |
| loading | access beyond struct skb_frag at off 24 size 4 | 1 | find_next_mappable_frag |
| loading | access beyond struct sock at off 1008 size 8 | 1 | __inet_bhash2_update_saddr |
| loading | access beyond struct sock at off 1016 size 8 | 1 | __udp_enqueue_schedule_skb |
| loading | access beyond struct sock at off 1032 size 8 | 1 | udp_destruct_common |
| loading | access beyond struct sock at off 1056 size 1 | 1 | skb_consume_udp |
| loading | access beyond struct sock at off 1104 size 4 | 1 | tcp_rtx_probe0_timed_out |
| loading | access beyond struct sock at off 1162 size 1 | 1 | tcp_write_timer_handler |
| loading | access beyond struct sock at off 1166 size 2 | 1 | tcp_mss_to_mtu |
| loading | access beyond struct sock at off 1171 size 1 | 1 | __tcp_send_ack |
| loading | access beyond struct sock at off 1172 size 4 | 1 | tcp_send_delayed_ack |
| loading | access beyond struct sock at off 1176 size 4 | 1 | tcp_sock_set_keepidle_locked |
| loading | access beyond struct sock at off 1180 size 2 | 1 | tcp_measure_rcv_mss |
| loading | access beyond struct sock at off 1184 size 4 | 1 | tcp_sync_mss |
| loading | access beyond struct sock at off 1196 size 4 | 1 | tcp_mtu_check_reprobe |
| loading | access beyond struct sock at off 1200 size 4 | 1 | tcp_clamp_probe0_to_user_timeout |
| loading | access beyond struct sock at off 1336 size 8 | 1 | tcp_mark_skb_lost |
| loading | access beyond struct sock at off 1375 size 1 | 1 | tcp_recvmsg_locked |
| loading | access beyond struct sock at off 1388 size 4 | 1 | tcp_set_rto |
| loading | access beyond struct sock at off 1396 size 2 | 1 | tcp_initialize_rcv_mss |
| loading | access beyond struct sock at off 1400 size 4 | 1 | tcp_ack |
| loading | access beyond struct sock at off 1404 size 4 | 1 | tcp_update_pacing_rate |
| loading | access beyond struct sock at off 1412 size 4 | 1 | tcp_ack_update_rtt |
| loading | access beyond struct sock at off 1536 size 8 | 1 | tcp_pacing_check |
| loading | access beyond struct sock at off 1568 size 8 | 1 | tcp_send_synack |
| loading | access beyond struct sock at off 1578 size 2 | 1 | tcp_ecn_received_counters |
| loading | access beyond struct sock at off 1612 size 4 | 1 | tcp_set_window_clamp |
| loading | access beyond struct sock at off 1680 size 4 | 1 | tcp_rcv_rtt_measure_ts |
| loading | access beyond struct sock at off 1686 size 1 | 1 | tcp_validate_incoming |
| loading | access beyond struct sock at off 1690 size 2 | 1 | tcp_sndbuf_expand |
| loading | access beyond struct sock at off 1704 size 4 | 1 | tcp_child_process |
| loading | access beyond struct sock at off 1712 size 4 | 1 | __tcp_ack_snd_check |
| loading | access beyond struct sock at off 1776 size 4 | 1 | tcp_rcv_space_adjust |
| loading | access beyond struct sock at off 1792 size 4 | 1 | tcp_rcvbuf_grow |
| loading | access beyond struct sock at off 1853 size 1 | 1 | tcp_rack_mark_lost |
| loading | access beyond struct sock at off 1864 size 4 | 1 | tcp_enable_tx_delay |
| loading | access beyond struct sock at off 1872 size 4 | 1 | tcp_rack_detect_loss |
| loading | access beyond struct sock at off 1892 size 4 | 1 | tcp_cwnd_reduction |
| loading | access beyond struct sock at off 1900 size 4 | 1 | tcp_send_challenge_ack |
| loading | access beyond struct sock at off 2164 size 4 | 1 | tcp_v4_mtu_reduced |
| loading | access beyond struct sock at off 2196 size 4 | 1 | tcp_create_openreq_child |
| loading | access beyond struct sock at off 2208 size 1 | 1 | tcp_set_state |
| loading | access beyond struct sock at off 2232 size 8 | 1 | tcp_syn_options |
| loading | access beyond struct sock at off 724 size 4 | 1 | netlink_getname |
| loading | access beyond struct sock at off 728 size 8 | 1 | tcp_v4_connect |
| loading | access beyond struct sock at off 732 size 4 | 1 | netlink_update_subscriptions |
| loading | access beyond struct sock at off 740 size 1 | 1 | __ip_sock_set_tos |
| loading | access beyond struct sock at off 743 size 1 | 1 | ipv4_sk_update_pmtu |
| loading | access beyond struct sock at off 768 size 8 | 1 | ip_mc_drop_socket |
| loading | access beyond struct sock at off 776 size 4 | 1 | ip_send_unicast_reply |
| loading | access beyond struct sock at off 940 size 1 | 1 | udp_queue_rcv_one_skb |
| loading | access beyond struct sock at off 984 size 4 | 1 | __inet_listen_sk |
| loading | access beyond struct spinlock at off 0 size 8 | 1 | pde_subdir_find |
| loading | access beyond struct tcpm_hash_bucket at off 8 size 8 | 1 | tcp_metrics_flush_all |
| loading | access beyond struct timer_list at off 168 size 8 | 1 | call_rcu_tasks_generic_timer |
| loading | access beyond struct timer_list at off 56 size 4 | 1 | blk_stat_timer_fn |
| loading | access beyond struct timer_list at off 96 size 8 | 1 | ip_expire |
| loading | access beyond struct trace_entry at off 20 size 1 | 1 | trace_raw_output_neigh_create |
| loading | access beyond struct trace_entry at off 21 size 1 | 1 | trace_ctxwake_print |
| loading | access beyond struct trace_entry at off 24 size 2 | 1 | trace_raw_output_tcp_retransmit_synack |
| loading | access beyond struct trace_entry at off 25 size 1 | 1 | trace_raw_output_mmap_lock_acquire_returned |
| loading | access beyond struct trace_entry at off 26 size 2 | 1 | trace_raw_output_net_dev_start_xmit |
| loading | access beyond struct trace_entry at off 30 size 2 | 1 | trace_raw_output_inet_sock_set_state |
| loading | access beyond struct trace_entry at off 32 size 1 | 1 | trace_raw_output_net_dev_rx_verbose_template |
| loading | access beyond struct trace_entry at off 32 size 2 | 1 | trace_raw_output_ext4_ext_show_extent |
| loading | access beyond struct trace_entry at off 34 size 1 | 1 | trace_raw_output_leases_conflict |
| loading | access beyond struct trace_entry at off 36 size 1 | 1 | trace_raw_output_mm_filemap_op_page_cache |
| loading | access beyond struct trace_entry at off 36 size 2 | 1 | trace_raw_output_icmp_send |
| loading | access beyond struct trace_entry at off 48 size 2 | 1 | trace_raw_output_ext4_remove_blocks |
| loading | access beyond struct trace_entry at off 48 size 4 | 1 | trace_raw_output_alloc_vmap_area |
| loading | access beyond struct trace_entry at off 52 size 4 | 1 | trace_raw_output_pstate_sample |
| loading | access beyond struct trace_entry at off 56 size 4 | 1 | trace_raw_output_writeback_write_inode_template |
| loading | access beyond struct trace_entry at off 58 size 2 | 1 | trace_raw_output_fib_table_lookup |
| loading | access beyond struct trace_entry at off 62 size 1 | 1 | trace_raw_output_tcp_cong_state_set |
| loading | access beyond struct trace_entry at off 64 size 2 | 1 | trace_raw_output_mark_victim |
| loading | access beyond struct trace_entry at off 64 size 4 | 1 | trace_raw_output_writeback_work_class |
| loading | access beyond struct trace_entry at off 64 size 8 | 1 | trace_raw_output_tcp_event_sk |
| loading | access beyond struct trace_entry at off 72 size 4 | 1 | trace_raw_output_sock_exceed_buf_limit |
| loading | access beyond struct trace_entry at off 72 size 8 | 1 | trace_raw_output_mm_shrink_slab_start |
| loading | access beyond struct trace_entry at off 76 size 2 | 1 | trace_raw_output_tcp_probe |
| loading | access beyond struct trace_entry at off 88 size 4 | 1 | trace_raw_output_wbc_class |
| loading | access beyond struct trace_entry at off 9 size 1 | 1 | trace_raw_output_percpu_alloc_percpu_fail |
| loading | access beyond struct tso_dma_map at off 352 size 8 | 1 | tso_dma_map_cleanup |
| loading | access beyond struct tty_port at off 392 size 8 | 1 | uart_tty_port_shutdown |
| loading | access beyond struct uart_port at off 584 size 4 | 1 | serial8250_do_set_termios |
| loading | access beyond struct uart_port at off 588 size 2 | 1 | serial8250_enable_ms |
| loading | access beyond struct uart_port at off 596 size 1 | 1 | serial8250_stop_tx |
| loading | access beyond struct uart_port at off 598 size 1 | 1 | serial8250_stop_rx |
| loading | access beyond struct uart_port at off 599 size 1 | 1 | serial8250_break_ctl |
| loading | access beyond struct uart_port at off 601 size 1 | 1 | serial8250_config_port |
| loading | access beyond struct ubuf_info at off 22 size 1 | 1 | msg_zerocopy_complete |
| loading | access beyond struct uid_gid_extent at off 8 size 8 | 1 | map_id_range_up |
| loading | access beyond struct vfsmount at off 256 size 8 | 1 | pin_insert |
| loading | access beyond struct vfsmount at off 56 size 8 | 1 | path_from_stashed |
| loading | access beyond struct virtio_device at off 608 size 8 | 1 | del_vq |
| loading | access beyond struct virtio_device at off 826 size 2 | 1 | vp_del_vqs |
| loading | access beyond struct virtio_device at off 872 size 8 | 1 | vp_setup_vq |
| loading | access beyond struct virtio_device at off 896 size 8 | 1 | vp_find_vqs_msix |
| loading | access beyond struct wait_queue_entry at off 48 size 8 | 1 | blk_mq_dispatch_wake |
| loading | access beyond struct wait_queue_entry at off 56 size 8 | 1 | rq_qos_wake_function |
| loading | access beyond struct work_struct at off 120 size 8 | 1 | process_srcu |
| loading | access beyond struct work_struct at off 146 size 1 | 1 | module_section_image_free_work |
| loading | access beyond struct work_struct at off 64 size 4 | 1 | call_usermodehelper_exec_work |
| loading | access beyond struct work_struct at off 84 size 4 | 1 | smp_call_on_cpu_callback |
| loading | access beyond struct work_struct at off 96 size 8 | 1 | srcu_invoke_callbacks |
| loading | access beyond struct xdp_md at off 52 size 4 | 1 | bpf_dynptr_from_xdp |
| loading | access beyond struct zoneref at off 24 size 4 | 1 | __next_zones_zonelist |
| loading | access beyond the end of member active_rcu_locks (mend:124) in struct bpf_verifier_state with off 120 size 8 | 1 | bpf_free_verifier_state |
| loading | access beyond the end of member bypass_spec_v1 (mend:2161) in struct bpf_verifier_env with off 2160 size 8 | 1 | __add_used_btf |
| loading | access beyond the end of member code (mend:1) in struct bpf_insn with off 0 size 4 | 1 | verifier_remove_insns |
| loading | access beyond the end of member code (mend:1) in struct bpf_insn with off 0 size 8 | 1 | bpf_opt_remove_nops |
| loading | access beyond the end of member data (mend:28) in struct qdisc_skb_cb with off 24 size 8 | 1 | sch_frag_xmit |
| loading | access beyond the end of member descriptor_type (mend:9) in struct acpi_namespace_node with off 8 size 8 | 1 | acpi_ev_asynch_execute_gpe_method |
| loading | access beyond the end of member duplex (mend:9) in struct ethtool_link_settings with off 8 size 8 | 1 | ethtool_virtdev_validate_cmd |
| loading | access beyond the end of member envp_idx (mend:540) in struct kobj_uevent_env with off 536 size 8 | 1 | zap_modalias_env |
| loading | access beyond the end of member flags (mend:9) in struct screen_info with off 8 size 8 | 1 | parse_boot_params |
| loading | access beyond the end of member hashshift (mend:12) in struct (anon) with off 8 size 8 | 1 | __futex_hash |
| loading | access beyond the end of member is_real (mend:1) in struct ovl_dir_file with off 0 size 8 | 1 | ovl_cache_put |
| loading | access beyond the end of member loaded_mm_asid (mend:18) in struct tlb_state with off 16 size 8 | 1 | check_deadlock_AA |
| loading | access beyond the end of member max_header (mend:316) in struct proto with off 312 size 8 | 1 | unix_bpf_build_proto |
| loading | access beyond the end of member microcode (mend:332) in struct cpuinfo_x86 with off 328 size 8 | 1 | arch_cpu_finalize_init |
| loading | access beyond the end of member native_stack_region (mend:25) in struct bpf_reg_state with off 24 size 8 | 1 | regs_exact |
| loading | access beyond the end of member nr_zones (mend:3716) in struct pglist_data with off 3712 size 8 | 1 | nr_free_zone_pages |
| loading | access beyond the end of member offset (mend:4) in struct btf_field with off 0 size 8 | 1 | btf_record_equal |
| loading | access beyond the end of member precise (mend:113) in struct bpf_reg_state with off 112 size 8 | 1 | check_mem_reg |
| loading | access beyond the end of member s_iflags (mend:140) in struct fs_context with off 136 size 8 | 1 | vfs_dup_fs_context |
| loading | access beyond the end of member seq (mend:44) in struct saved with off 40 size 8 | 1 | nd_alloc_stack |
| loading | access beyond the end of member tp_len (mend:28) in struct arch_specific_insn with off 24 size 8 | 1 | init_aggr_kprobe |
| loading | access beyond the end of member type (mend:1) in struct icmphdr with off 0 size 8 | 1 | ping_v4_push_pending_frames |
| loading | access beyond the end of member type (mend:20) in struct trace_event with off 16 size 8 | 1 | find_event_field |
| loading | access beyond the end of member type_off (mend:12) in struct btf_header with off 8 size 8 | 1 | btf_check_sec_info |
| loading | access beyond the end of member wd_cpu (mend:196) in struct clocksource with off 192 size 8 | 1 | register_refined_jiffies |
| loading | arg#0 pointer type STRUCT irq_data must point to scalar, or struct with scalar | 1 | hpet_clkevt_msi_resume |
| loading | arg#0 pointer type STRUCT ns_common must point to scalar, or struct with scalar | 1 | nsfs_evict |
| loading | arg#0 pointer type STRUCT prog_test_ref_kfunc must point to scalar, or struct with scalar | 1 | bpf_kfunc_call_test_release_dtor |
| loading | arg#0 pointer type STRUCT xregs_state must point to scalar, or struct with scalar | 1 | intel_pmu_arch_lbr_read_xsave |
| loading | arg#0 reference type('UNKNOWN (anon)') candidate matching error: -22 | 1 | bpf_iter_init_seq_net |
| loading | arg#1 reference type('STRUCT console') is ambiguous | 1 | show_console_dev |
| loading | arg#1 reference type('STRUCT irq_info') is ambiguous | 1 | serial8250_interrupt |
| loading | arg#2 has pointer tag, but is not a pointer type | 1 | check_cand_cache |
| loading | arg#3 has pointer tag, but is not a pointer type | 1 | adjust_scalar_min_max_vals |
| loading | arg#5 has pointer tag, but is not a pointer type | 1 | arg_track_join |
| loading | cannot access ptr member child with moff 24 in struct acpi_namespace_node with off 24 size 1 | 1 | acpi_remove_gpe_handler |
| loading | cannot access ptr member f_cred with moff 48 in struct file with off 52 size 4 | 1 | loop_validate_file |
| loading | cannot access ptr member j_fs_dev with moff 1000 in struct journal_s with off 1000 size 1 | 1 | jbd2_journal_init_dev |
| loading | cannot access ptr member ki_complete with moff 16 in struct kiocb with off 21 size 1 | 1 | aio_poll_cancel |
| loading | cannot access ptr member next with moff 0 in struct (anon) with off 3 size 1 | 1 | sock_pfree |
| loading | cannot access ptr member next with moff 0 in struct callback_head with off 0 size 4 | 1 | kmem_cache_return_sheaf |
| loading | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | 1 | vfs_readlink |
| loading | cannot access ptr member pprev with moff 8 in struct hlist_node with off 13 size 1 | 1 | fib6_check_nexthop |
| loading | cannot access ptr member pprev with moff 8 in struct hlist_node with off 8 size 2 | 1 | nexthop_select_path |
| loading | cannot access ptr member prev with moff 8 in struct (anon) with off 12 size 4 | 1 | tcp_twsk_unique |
| loading | cannot access ptr member prev with moff 8 in struct list_head with off 12 size 4 | 1 | perf_trace_event_unreg |
| loading | cannot access ptr member prev with moff 8 in struct list_head with off 8 size 4 | 1 | alloc_frozen_pages_nolock_noprof |
| loading | cannot access ptr member remove with moff 32 in struct pnp_driver with off 32 size 1 | 1 | match_device |
| loading | cannot access ptr member sysctl_header with moff 0 in struct devinet_sysctl_table with off 0 size 1 | 1 | __devinet_sysctl_register |
| loading | cannot access ptr member sysctl_header with moff 0 in struct neigh_sysctl_table with off 0 size 1 | 1 | neigh_sysctl_register |
| loading | cannot access ptr member used_maps with moff 88 in struct bpf_verifier_env with off 92 size 4 | 1 | acquire_reference_state |
| loading | infinite loop detected at insn 106 | 1 | acpi_ut_check_address_range |
| loading | infinite loop detected at insn 113 | 1 | __arg_track_join |
| loading | infinite loop detected at insn 125 | 1 | acpi_ds_exec_end_control_op |
| loading | infinite loop detected at insn 129 | 1 | find_oprom |
| loading | infinite loop detected at insn 145 | 1 | trace_print_array_seq |
| loading | infinite loop detected at insn 155 | 1 | ovl_lookup_real |
| loading | infinite loop detected at insn 212 | 1 | ftrace_dump |
| loading | infinite loop detected at insn 215 | 1 | ipv6_find_hdr |
| loading | infinite loop detected at insn 300 | 1 | acpi_ps_complete_final_op |
| loading | infinite loop detected at insn 45 | 1 | idr_get_next_ul |
| loading | infinite loop detected at insn 476 | 1 | pci_setup_device |
| loading | infinite loop detected at insn 48 | 1 | pcie_bandwidth_available |
| loading | infinite loop detected at insn 62 | 1 | acpi_ut_subsystem_shutdown |
| loading | infinite loop detected at insn 65 | 1 | update_event_fields |
| loading | infinite loop detected at insn 66 | 1 | pcpu_find_block_fit |
| loading | infinite loop detected at insn 69 | 1 | __memblock_find_range_bottom_up |
| loading | infinite loop detected at insn 73 | 1 | vp_modern_probe |
| loading | infinite loop detected at insn 75 | 1 | __pci_find_next_ht_cap |
| loading | infinite loop detected at insn 79 | 1 | offset_readdir |
| loading | infinite loop detected at insn 80 | 1 | do_pci_enable_device |
| loading | infinite loop detected at insn 82 | 1 | wait_task_inactive |
| loading | infinite loop detected at insn 87 | 1 | bio_attempt_front_merge |
| loading | infinite loop detected at insn 91 | 1 | insn_get_prefixes |
| loading | infinite loop detected at insn 93 | 1 | ipv6_skip_exthdr |
| loading | infinite loop detected at insn 97 | 1 | iov_iter_extract_pages |
| loading | infinite loop detected at insn 99 | 1 | update_vsyscall |
| loading | invalid access to map value, value_size=72 off=255 size=1 | 1 | acpi_ut_validate_resource |
| loading | invalid access to memory, mem_size=0 off=-416 size=8 | 1 | bpf_struct_ops_get |
| loading | invalid access to memory, mem_size=0 off=-56 size=8 | 1 | devres_free |
| loading | invalid access to memory, mem_size=0 off=-8 size=4 | 1 | bpf_ringbuf_commit |
| loading | invalid access to memory, mem_size=0 off=-88 size=4 | 1 | proto_seq_show |
| loading | invalid access to memory, mem_size=0 off=0 size=16 | 1 | bpf_cpumask_release_dtor |
| loading | invalid access to memory, mem_size=0 off=4095 size=1 | 1 | path_mount |
| loading | invalid access to memory, mem_size=0 off=496 size=8 | 1 | init_once.20987 |
| loading | invalid access to memory, mem_size=1 off=-1 size=1 | 1 | repair_env_string |
| loading | invalid access to memory, mem_size=1 off=0 size=15 | 1 | __copy_instruction |
| loading | invalid access to memory, mem_size=1 off=255 size=1 | 1 | uuid_string |
| loading | invalid access to memory, mem_size=1 off=4 size=1 | 1 | acpi_ut_get_expected_return_types |
| loading | invalid access to memory, mem_size=1 off=5 size=1 | 1 | mac_address_string |
| loading | invalid access to memory, mem_size=1 off=511 size=1 | 1 | lookup_symbol_name |
| loading | invalid access to memory, mem_size=1 off=6 size=1 | 1 | __trace_find_cmdline |
| loading | invalid access to memory, mem_size=1 off=65534 size=1 | 1 | printk_sprint |
| loading | invalid access to memory, mem_size=1 off=8 size=8 | 1 | __func_get_name |
| loading | invalid access to memory, mem_size=104 off=104 size=1 | 1 | __sha256_final |
| loading | invalid access to memory, mem_size=112 off=112 size=8 | 1 | free_instance |
| loading | invalid access to memory, mem_size=112 off=192 size=8 | 1 | bpf_skb_copy |
| loading | invalid access to memory, mem_size=12 off=16 size=2 | 1 | ext4_cache_extents |
| loading | invalid access to memory, mem_size=12 off=16 size=4 | 1 | btf_func_proto_log |
| loading | invalid access to memory, mem_size=12 off=20 size=4 | 1 | check_zero_holes |
| loading | invalid access to memory, mem_size=128 off=4088 size=8 | 1 | reset_method_show |
| loading | invalid access to memory, mem_size=128 off=484 size=2 | 1 | netlink_autobind |
| loading | invalid access to memory, mem_size=1288 off=1772 size=4 | 1 | __p4_pmu_enable_event |
| loading | invalid access to memory, mem_size=13 off=24 size=8 | 1 | acpi_ev_pci_config_region_setup |
| loading | invalid access to memory, mem_size=136 off=152 size=1 | 1 | ipv4_confirm_neigh |
| loading | invalid access to memory, mem_size=136 off=524288 size=8 | 1 | bpf_local_storage_map_free |
| loading | invalid access to memory, mem_size=144 off=208 size=8 | 1 | shm_try_destroy_orphaned |
| loading | invalid access to memory, mem_size=15 off=32 size=8 | 1 | acpi_ev_notify_dispatch |
| loading | invalid access to memory, mem_size=16 off=-2 size=1 | 1 | ip_options_undo |
| loading | invalid access to memory, mem_size=16 off=-8 size=8 | 1 | node_pull_suffix |
| loading | invalid access to memory, mem_size=16 off=0 size=4088 | 1 | bpf_iter_bits_new |
| loading | invalid access to memory, mem_size=16 off=32 size=2 | 1 | rtnl_calcit |
| loading | invalid access to memory, mem_size=16 off=32 size=8 | 1 | intel_pmu_lbr_restore |
| loading | invalid access to memory, mem_size=16 off=620 size=4 | 1 | perf_event_groups_first |
| loading | invalid access to memory, mem_size=160 off=160 size=1 | 1 | ext4_inode_csum |
| loading | invalid access to memory, mem_size=168 off=176 size=8 | 1 | sysvipc_msg_proc_show |
| loading | invalid access to memory, mem_size=176 off=224 size=8 | 1 | probes_profile_seq_show |
| loading | invalid access to memory, mem_size=19 off=27 size=8 | 1 | pnpacpi_parse_allocated_vendor |
| loading | invalid access to memory, mem_size=2 off=4 size=4 | 1 | __inet_bind |
| loading | invalid access to memory, mem_size=2 off=5 size=1 | 1 | __static_call_validate |
| loading | invalid access to memory, mem_size=2 off=56 size=8 | 1 | ptype_seq_next |
| loading | invalid access to memory, mem_size=20 off=20 size=1 | 1 | tcp_parse_mss_option |
| loading | invalid access to memory, mem_size=20 off=20 size=4 | 1 | tcp_gro_receive |
| loading | invalid access to memory, mem_size=200 off=208 size=8 | 1 | inet_csk_route_child_sock |
| loading | invalid access to memory, mem_size=200 off=244 size=4 | 1 | tcp_v4_reqsk_send_ack |
| loading | invalid access to memory, mem_size=208 off=416 size=4 | 1 | skb_still_in_host_queue |
| loading | invalid access to memory, mem_size=2096 off=2096 size=8 | 1 | pfn_range_is_mapped |
| loading | invalid access to memory, mem_size=2096 off=2104 size=8 | 1 | acpi_mp_setup_reset |
| loading | invalid access to memory, mem_size=2096 off=4088 size=2 | 1 | acpi_ps_create_op |
| loading | invalid access to memory, mem_size=2112 off=2112 size=8 | 1 | net_failover_select_queue |
| loading | invalid access to memory, mem_size=2112 off=2120 size=8 | 1 | net_failover_slave_pre_register |
| loading | invalid access to memory, mem_size=2112 off=2136 size=8 | 1 | virtnet_tx_timeout |
| loading | invalid access to memory, mem_size=2112 off=2156 size=2 | 1 | virtnet_stats |
| loading | invalid access to memory, mem_size=2112 off=2158 size=2 | 1 | virtnet_xsk_wakeup |
| loading | invalid access to memory, mem_size=2112 off=2392 size=8 | 1 | virtnet_get_base_stats |
| loading | invalid access to memory, mem_size=224 off=228 size=4 | 1 | blk_mq_get_hctx_node |
| loading | invalid access to memory, mem_size=2344872 off=2345632 size=4 | 1 | check_abnormal_return |
| loading | invalid access to memory, mem_size=2387 off=2387 size=1 | 1 | acpi_ut_match_predefined_method |
| loading | invalid access to memory, mem_size=24 off=32 size=8 | 1 | acpi_eval_osc |
| loading | invalid access to memory, mem_size=24 off=48 size=4 | 1 | vfs_dedupe_file_range |
| loading | invalid access to memory, mem_size=256 off=-108 size=4 | 1 | remove_entity_load_avg |
| loading | invalid access to memory, mem_size=256 off=256 size=1 | 1 | reserve_mem_find_by_name_nolock |
| loading | invalid access to memory, mem_size=256 off=256 size=4 | 1 | hpet_clkevt_set_state_periodic |
| loading | invalid access to memory, mem_size=256 off=280 size=8 | 1 | count_semcnt |
| loading | invalid access to memory, mem_size=2624 off=2640 size=4 | 1 | _e820__mapped_any |
| loading | invalid access to memory, mem_size=304 off=304 size=1 | 1 | pnp_fixup_device |
| loading | invalid access to memory, mem_size=3136 off=3480 size=8 | 1 | serial8250_remove |
| loading | invalid access to memory, mem_size=32 off=200 size=8 | 1 | mnt_may_suid |
| loading | invalid access to memory, mem_size=320 off=320 size=4 | 1 | array_map_mem_usage |
| loading | invalid access to memory, mem_size=320 off=336 size=4 | 1 | stack_map_mem_usage |
| loading | invalid access to memory, mem_size=320 off=344 size=8 | 1 | sock_map_link |
| loading | invalid access to memory, mem_size=320 off=356 size=4 | 1 | dev_map_mem_usage |
| loading | invalid access to memory, mem_size=320 off=376 size=8 | 1 | sysvipc_sem_proc_show |
| loading | invalid access to memory, mem_size=320 off=384 size=4 | 1 | operations_memory |
| loading | invalid access to memory, mem_size=320 off=424 size=8 | 1 | trie_mem_usage |
| loading | invalid access to memory, mem_size=320 off=824 size=4 | 1 | htab_map_mem_usage |
| loading | invalid access to memory, mem_size=328 off=328 size=4 | 1 | arp_solicit |
| loading | invalid access to memory, mem_size=352 off=352 size=1 | 1 | ethtool_str_to_medium |
| loading | invalid access to memory, mem_size=36 off=36 size=1 | 1 | acpi_ut_verify_checksum |
| loading | invalid access to memory, mem_size=38 off=40 size=1 | 1 | acpi_install_method |
| loading | invalid access to memory, mem_size=4 off=16 size=8 | 1 | __wrmsr_on_cpu |
| loading | invalid access to memory, mem_size=4 off=4 size=2 | 1 | fib_gw_from_via |
| loading | invalid access to memory, mem_size=4 off=65538 size=1 | 1 | nla_strdup |
| loading | invalid access to memory, mem_size=4 off=8 size=1 | 1 | rtnl_validate_mdb_entry_del_bulk |
| loading | invalid access to memory, mem_size=4 off=8 size=8 | 1 | devm_irq_match |
| loading | invalid access to memory, mem_size=40 off=40 size=1 | 1 | linked_regs_pack |
| loading | invalid access to memory, mem_size=48 off=64 size=4 | 1 | traceprobe_define_arg_fields |
| loading | invalid access to memory, mem_size=48 off=72 size=8 | 1 | trace_probe_match_command_args |
| loading | invalid access to memory, mem_size=48 off=96 size=8 | 1 | trace_probe_compare_arg_type |
| loading | invalid access to memory, mem_size=480 off=-152 size=8 | 1 | pci_dma_configure |
| loading | invalid access to memory, mem_size=480 off=-16 size=8 | 1 | platform_uevent |
| loading | invalid access to memory, mem_size=480 off=1256 size=4 | 1 | msi_mode_show |
| loading | invalid access to memory, mem_size=488 off=1024 size=8 | 1 | sk_busy_loop_end |
| loading | invalid access to memory, mem_size=5 off=5 size=1 | 1 | pnpacpi_parse_dma_option |
| loading | invalid access to memory, mem_size=504 off=-224 size=4 | 1 | ext4_get_branch |
| loading | invalid access to memory, mem_size=504 off=-40 size=8 | 1 | ext4_update_inode_size |
| loading | invalid access to memory, mem_size=504 off=-640 size=8 | 1 | blkdev_iomap_begin |
| loading | invalid access to memory, mem_size=504 off=656 size=8 | 1 | __remove_pending |
| loading | invalid access to memory, mem_size=504 off=666 size=2 | 1 | ext4_read_inline_link |
| loading | invalid access to memory, mem_size=504 off=848 size=8 | 1 | ext4_xattr_block_csum |
| loading | invalid access to memory, mem_size=552 off=552 size=4 | 1 | ext4_show_options |
| loading | invalid access to memory, mem_size=56 off=248 size=1 | 1 | acpi_rs_convert_resource_to_aml |
| loading | invalid access to memory, mem_size=6 off=-8 size=8 | 1 | fib_trie_seq_show |
| loading | invalid access to memory, mem_size=6 off=6 size=1 | 1 | oops_setup |
| loading | invalid access to memory, mem_size=64 off=104 size=4 | 1 | vp_active_vq |
| loading | invalid access to memory, mem_size=64 off=524280 size=8 | 1 | bpf_lru_push_free |
| loading | invalid access to memory, mem_size=64 off=64 size=4 | 1 | pcpu_dump_alloc_info |
| loading | invalid access to memory, mem_size=64 off=72 size=8 | 1 | setup_pebs_adaptive_sample_data |
| loading | invalid access to memory, mem_size=64 off=96 size=8 | 1 | dev_uevent_filter |
| loading | invalid access to memory, mem_size=7 off=7 size=1 | 1 | pnpacpi_parse_irq_option |
| loading | invalid access to memory, mem_size=712 off=1100 size=4 | 1 | tcp_delack_max |
| loading | invalid access to memory, mem_size=712 off=1120 size=8 | 1 | tcp_tso_segs |
| loading | invalid access to memory, mem_size=712 off=1128 size=8 | 1 | tcp_mtu_to_mss |
| loading | invalid access to memory, mem_size=712 off=1320 size=4 | 1 | tcp_get_info |
| loading | invalid access to memory, mem_size=712 off=1352 size=4 | 1 | tcp_current_mss |
| loading | invalid access to memory, mem_size=712 off=1374 size=1 | 1 | tcp_openreq_init_rwin |
| loading | invalid access to memory, mem_size=712 off=2196 size=4 | 1 | tcp_set_keepalive |
| loading | invalid access to memory, mem_size=712 off=712 size=8 | 1 | netlink_has_listeners |
| loading | invalid access to memory, mem_size=712 off=720 size=4 | 1 | tcp_get_metrics |
| loading | invalid access to memory, mem_size=712 off=745 size=1 | 1 | udp_unicast_rcv_skb |
| loading | invalid access to memory, mem_size=712 off=952 size=4 | 1 | unix_inq_len |
| loading | invalid access to memory, mem_size=8 off=-8 size=8 | 1 | argv_free |
| loading | invalid access to memory, mem_size=8 off=1 size=8 | 1 | __bitmap_shift_left |
| loading | invalid access to memory, mem_size=8 off=12 size=4 | 1 | print_bpf_insn |
| loading | invalid access to memory, mem_size=8 off=16 size=4 | 1 | __bpf_get_stackid |
| loading | invalid access to memory, mem_size=8 off=240 size=8 | 1 | populate_cand_cache |
| loading | invalid access to memory, mem_size=8 off=4 size=8 | 1 | acpi_parse_lapic_addr_ovr |
| loading | invalid access to memory, mem_size=8 off=40 size=8 | 1 | __nh_valid_dump_req |
| loading | invalid access to memory, mem_size=8 off=8 size=1 | 1 | acpi_parse_x2apic_nmi |
| loading | invalid access to memory, mem_size=8 off=8 size=2 | 1 | acpi_parse_int_src_ovr |
| loading | invalid access to memory, mem_size=80 off=104 size=8 | 1 | bpf_tracing_link_show_fdinfo |
| loading | invalid access to memory, mem_size=80 off=80 size=4 | 1 | irq_create_of_mapping |
| loading | invalid access to memory, mem_size=80 off=96 size=8 | 1 | bpf_tracing_link_fill_link_info |
| loading | invalid access to memory, mem_size=8192 off=8196 size=1 | 1 | find_isa_irq_pin |
| loading | invalid access to memory, mem_size=8224 off=8224 size=1 | 1 | acpi_pnp_match |
| loading | invalid access to memory, mem_size=848 off=-8 size=4 | 1 | m_show |
| loading | invalid access to memory, mem_size=88 off=88 size=8 | 1 | show_map |
| loading | invalid access to memory, mem_size=9 off=16 size=8 | 1 | acpi_get_parent |
| loading | invalid access to memory, mem_size=9 off=32 size=8 | 1 | acpi_get_next_object |
| loading | invalid access to memory, mem_size=9216 off=9233 size=1 | 1 | find_isa_irq_apic |
| loading | invalid access to memory, mem_size=96 off=1008 size=8 | 1 | bpf_prog_mark_insn_arrays_ready |
| loading | invalid access to memory, mem_size=96 off=96 size=1 | 1 | bpf_insn_prepare_dump |
| loading | invalid access to memory, mem_size=96 off=96 size=8 | 1 | bpf_prog_calc_tag |
| loading | invalid func unknown#10080 | 1 | check_xstate_against_struct |
| loading | invalid func unknown#1048 | 1 | ext4fs_dirhash |
| loading | invalid func unknown#1064 | 1 | __x64_sys_process_madvise |
| loading | invalid func unknown#1184 | 1 | ep_remove |
| loading | invalid func unknown#1288 | 1 | fixup_exception |
| loading | invalid func unknown#1544 | 1 | intel_pmu_lbr_init |
| loading | invalid func unknown#1640 | 1 | ext4_ioctl |
| loading | invalid func unknown#17184 | 1 | wait_consider_task |
| loading | invalid func unknown#1880 | 1 | bpf_obj_free_fields |
| loading | invalid func unknown#1888 | 1 | ext4_xattr_inode_update_ref |
| loading | invalid func unknown#2072 | 1 | __bpf_redirect |
| loading | invalid func unknown#2224 | 1 | jbd2_log_do_checkpoint |
| loading | invalid func unknown#2688 | 1 | mask_and_ack_8259A |
| loading | invalid func unknown#3040 | 1 | do_io_getevents |
| loading | invalid func unknown#3472 | 1 | generic_setlease |
| loading | invalid func unknown#4144 | 1 | rb_get_reader_page |
| loading | invalid func unknown#4184 | 1 | refcount_warn_saturate |
| loading | invalid func unknown#4560 | 1 | lo_ioctl |
| loading | invalid func unknown#5936 | 1 | intel_pmu_disable_event |
| loading | invalid func unknown#5976 | 1 | perf_ioctl |
| loading | invalid func unknown#616 | 1 | sk_ioctl |
| loading | invalid func unknown#6184 | 1 | ptrace_request |
| loading | invalid func unknown#7952 | 1 | perf_read |
| loading | invalid func unknown#8600 | 1 | cgroup_init |
| loading | invalid read from stack R2 off=0 size=8 | 1 | mapping_try_invalidate |
| loading | invalid read from stack R5 off=0 size=1 | 1 | x86_pmu_add |
| loading | invalid read from stack R6 off=72 size=8 | 1 | bus_sort_breadthfirst |
| loading | invalid read from stack R9 off=8 size=4 | 1 | init_memory_mapping |
| loading | invalid size of register fill | 1 | check_reg_type_with_state |
| loading | invalid unbounded variable-offset write to stack R4 | 1 | insn_array_update_elem |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffff8) off=0 size=8 | 1 | acpi_ds_create_operands |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffffe) off=0 size=2 | 1 | zlib_inflate_table |
| loading | invalid write to stack R4 off=0 size=1 | 1 | sock_sendmsg |
| loading | invalid write to stack R6 off=0 size=4 | 1 | irq_domain_xlate_twothreecell |
| loading | math between fp pointer and register with unbounded min value is not allowed | 1 | intel_pmu_lbr_save_brstack |
| loading | math between percpu_mem pointer and -2109636608 is not allowed | 1 | free_percpu |
| loading | math between trusted_ptr_ pointer and 2147483648 is not allowed | 1 | arch_setup_zero_pages |
| loading | math between untrusted_ptr_ pointer and 4294967263 is not allowed | 1 | insn_get_addr_ref |
| loading | math between untrusted_ptr_ pointer and 8224014511697361600 is not allowed | 1 | unlock_buffer |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_next | 1 | kmem_cache_iter_seq_next |
| loading | program must be sleepable to call sleepable kfunc strnlen_user | 1 | strndup_user |
| loading | recursive call from ___pskb_trim() to ___pskb_trim() | 1 | ___pskb_trim |
| loading | recursive call from __bpf_core_types_are_compat() to __bpf_core_types_are_compat() | 1 | __bpf_core_types_are_compat |
| loading | recursive call from __bpf_core_types_match() to __bpf_core_types_match() | 1 | __bpf_core_types_match |
| loading | recursive call from __btf_type_is_scalar_struct() to __btf_type_is_scalar_struct() | 1 | __btf_type_is_scalar_struct |
| loading | recursive call from __change_page_attr_set_clr() to __change_page_attr_set_clr() | 1 | __change_page_attr_set_clr |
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
| loading | recursive call from entry_free() to entry_free() | 1 | entry_free |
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
| loading | sleepable global function __sys_bpf() called in non-sleepable prog | 1 | __x64_sys_bpf |
| loading | sleepable global function copy_clone_args_from_user() called in non-sleepable prog | 1 | __x64_sys_clone3 |
| loading | sleepable global function do_semtimedop() called in non-sleepable prog | 1 | __x64_sys_semop |
| loading | sleepable global function ioctl_preallocate() called in non-sleepable prog | 1 | file_ioctl |
| loading | sleepable global function kfifo_copy_from_user() called in non-sleepable prog | 1 | __kfifo_from_user |
| loading | sleepable global function perf_copy_attr() called in non-sleepable prog | 1 | __x64_sys_perf_event_open |
| loading | sleepable global function wants_mount_setattr() called in non-sleepable prog | 1 | __x64_sys_mount_setattr |
| loading | struct (anon) doesn't have field at offset 12 | 1 | ptrace_setsiginfo |
| loading | struct acpi_object_common doesn't have field at offset 13 | 1 | acpi_ex_opcode_1A_0T_1R |
| loading | struct bpf_map doesn't have field at offset 36 | 1 | check_and_init_map_value |
| loading | struct bpf_native_abi doesn't have field at offset 25 | 1 | native_call_abi |
| loading | struct bpf_struct_ops_map doesn't have field at offset 456 | 1 | bpf_struct_ops_map_free_image |
| loading | struct ext4_dir_entry doesn't have field at offset 263 | 1 | ext4_dx_csum |
| loading | struct ext4_renament doesn't have field at offset 25 | 1 | ext4_resetent |
| loading | struct ext4_xattr_search doesn't have field at offset 36 | 1 | ext4_xattr_block_set |
| loading | struct file_operations doesn't have field at offset 12 | 1 | tty_default_fops |
| loading | struct iov_iter doesn't have field at offset 3 | 1 | dup_iter |
| loading | struct ma_state doesn't have field at offset 84 | 1 | push_data_sib |
| loading | struct perf_branch_entry doesn't have field at offset 17 | 1 | __intel_pmu_snapshot_branch_stack |
| loading | struct tty_ldisc_ops doesn't have field at offset 12 | 1 | n_tty_inherit_ops |
| loading | unreachable insn 103 | 1 | __bpf_strnstr |
| loading | unreachable insn 128 | 1 | __import_iovec |
| loading | unreachable insn 136 | 1 | fixup_pi_owner |
| loading | unreachable insn 176 | 1 | futex_wait_setup |
| loading | unreachable insn 194 | 1 | futex_lock_pi_atomic |
| loading | unreachable insn 201 | 1 | futex_wait_multiple_setup |
| loading | unreachable insn 226 | 1 | get_futex_key |
| loading | unreachable insn 24 | 1 | copy_iovec_from_user |
| loading | unreachable insn 26 | 1 | handle_exit_race |
| loading | unreachable insn 28 | 1 | copy_compat_iovec_from_user |
| loading | unreachable insn 30 | 1 | bpf_strchrnul |
| loading | unreachable insn 31 | 1 | bpf_strrchr |
| loading | unreachable insn 37 | 1 | fault_in_readable |
| loading | unreachable insn 40 | 1 | bpf_strnchr |
| loading | unreachable insn 42 | 1 | copy_from_kernel_nofault |
| loading | unreachable insn 43 | 1 | strnlen_user |
| loading | unreachable insn 46 | 1 | check_zeroed_user |
| loading | unreachable insn 62 | 1 | strncpy_from_user |
| loading | unreachable insn 638 | 1 | futex_requeue |
| loading | unreachable insn 75 | 1 | __bpf_strncasecmp |
| loading | value -120259084288 makes trusted_ptr_ pointer be out of bounds | 1 | dev_fill_forward_path |
| loading | value -12884901888 makes trusted_ptr_ pointer be out of bounds | 1 | __collect_linked_regs |
| loading | value -17179869184 makes ptr_ pointer be out of bounds | 1 | update_saved_topdown_regs |
| loading | value -2147483648 makes untrusted_ptr_ pointer be out of bounds | 1 | scalar_reg_for_stack |
| loading | value -257698037760 makes untrusted_ptr_ pointer be out of bounds | 1 | check_ptr_to_map_access |
| loading | value -4294967295 makes untrusted_ptr_ pointer be out of bounds | 1 | rb_update_meta_page |
| loading | value -51539607552 makes rdonly_mem pointer be out of bounds | 1 | microcode_fini_cpu_amd |
| loading | value -51539607552 makes trusted_ptr_ pointer be out of bounds | 1 | intel_pmu_lbr_filter |
| loading | value -85899345920 makes untrusted_ptr_ pointer be out of bounds | 1 | __rtnl_unregister_many |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| — | None recorded at this stage | — | — |

Result: verified.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.
