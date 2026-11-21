# Kernel measurement

Path: build. Stage: verification.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `c6426300d83284b1a41d6fc039ca20944912e017`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 6538240 B, 2026-11-20T20:18:05+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 176860424 B, 2026-11-20T20:17:53+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 5006336 B, 2026-11-20T18:26:03+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 153108960 B, 2026-11-20T18:25:57+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 31692 |
| compiled | 31692 |
| running_ebpf_from_boot | unknown |
| verified | 20980 |
| live_replaceable | unknown |
| native | unknown |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | native | network | True | 1 |  |  |  |
| boot | native | filesystems | True | 1 |  |  |  |
| boot | native | isolation | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| boot | aot | network | True | 1 |  |  |  |
| boot | aot | filesystems | True | 1 |  |  |  |
| boot | aot | isolation | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 3684 | 174 | R1 invalid mem access 'rcu_ptr_or_null_' | page_fault_oops; perf_trace_task_prctl_unknown; perf_trace_cpuhp_exit |
| offset_bounds | 1367 | 513 | value -17179869184 makes rdonly_mem pointer be out of bounds | phys_pud_init; bpf_tail_call_direct_fixup; add_sysfs_param |
| memory_bounds | 1358 | 563 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; process_scheduled_works; set_memory_uc |
| other | 907 | 123 | program of this type cannot use helper bpf_unspec#0 | phys_p4d_init; kernel_ident_mapping_free; flush_tlb_multi |
| program_context | 342 | 46 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 208 | 118 | recursive call from __nla_validate_parse() to __nla_validate_parse() | check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id; btf_native_pointer_word |
| stack | 87 | 32 | invalid size of register spill | __arg_track_join; intel_pmu_drain_pebs_icl; record_print_text |
| ownership | 75 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 63 | 20 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| memory_alignment | 23 | 5 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | uart_ioctl; folio_lock_anon_vma_read; __x64_sys_getdents |
| pointer_member_access | 23 | 9 | cannot access ptr member name with moff 0 in struct aa_policy with off 0 size 4 | trace_event_dyn_try_get_ref; trace_event_dyn_put_ref; d_add |
| loop_bound | 17 | 17 | infinite loop detected at insn 55 | tracing_wait_pipe; update_tracer_options; acpi_power_get_inferred_state |
| register_initialization | 5 | 3 | R2 !read_ok | hash_cands; verify_reserved_gdb; ext4_xattr_value_same |
| scalar_argument | 3 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |

Recorded entries by tier: trusted 8165 unknown 2547 verified 20980.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1967 |
| aot_outside_core_text | 21 |
| runtime_hang | 6 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | program of this type cannot use helper bpf_unspec#0 | 432 | ____sys_recvmsg; __arch_hweight32; __arch_hweight64 |
| loading | R1 invalid mem access 'rcu_ptr_or_null_' | 430 | ____ip_mc_inc_group; __audit_ptrace; __cgroup_procs_write |
| loading | math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed | 412 | __cgroup_account_cputime; __cgroup_account_cputime_field; __ftrace_clear_event_pids |
| loading | R1 invalid mem access 'scalar' | 238 | ___slab_alloc; __initstub__kmod_amd_nb__347_331_init_amd_nbs5; __kmem_cache_free_bulk |
| loading | invalid access to memory, mem_size=1 off=1 size=1 | 209 | __aa_find_or_create_ns; __acpi_device_modalias; __add_preferred_console |
| loading | program must be sleepable to call sleepable kfunc _copy_from_user | 187 | ____sys_sendmsg; ___bpf_copy_key; __copy_siginfo_from_user |
| loading | R1 invalid mem access 'ptr_or_null_' | 150 | __add_disk; __blk_mq_alloc_driver_tag; __bpf_async_init |
| loading | R2 invalid mem access 'scalar' | 112 | __access_remote_vm; __btf_resolve_size; __btf_verifier_log_type |
| loading | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 102 | __bpf_prog_enter_recur; __bpf_prog_enter_sleepable_recur; __bpf_prog_test_run_raw_tp |
| loading | invalid access to memory, mem_size=8 off=8 size=8 | 100 | __bh_read_batch; __do_pipe_flags; __memcat_p |
| loading | R6 invalid mem access 'scalar' | 97 | __bpf_prog_get; __change_pid; __dev_forward_skb2 |
| loading | math between mem_or_null pointer and register with unbounded min value is not allowed | 89 | ___p4d_free_tlb; ___pmd_free_tlb; ___pud_free_tlb |
| loading | R0 invalid mem access 'scalar' | 81 | __bpf_sk_lookup; __hw_addr_list_reconcile; __kernfs_setattr |
| loading | R2 invalid mem access 'rcu_ptr_or_null_' | 79 | __tcp_ack_snd_check; __tcp_cleanup_rbuf; __tcp_retransmit_skb |
| loading | R7 invalid mem access 'scalar' | 79 | __pci_restore_msi_state; __perf_pmu_remove; __static_call_update |
| loading | R8 invalid mem access 'scalar' | 75 | __bts_event_start; __rtnl_unregister_many; __sys_getsockname |
| loading | R2 invalid mem access 'ptr_or_null_' | 74 | __del_gendisk; __initstub__kmod_fsnotify__393_728_fsnotify_init1; __pci_enable_msix_range |
| loading | R3 invalid mem access 'mem_or_null' | 73 | ___neigh_create; __bpf_xdp_load_bytes; __execmem_cache_free |
| loading | R1 must be referenced or trusted | 72 | __console_rewind_all; __d_lookup_rcu; __page_cache_release |
| loading | R3 invalid mem access 'scalar' | 64 | __netdev_name_node_alt_destroy; __unregister_kprobe_top; __x64_sys_fsconfig |
| loading | invalid func unknown#976 | 62 | __x64_sys_fstatfs; __x64_sys_fstatfs64; __x64_sys_getitimer |
| loading | math between trusted_ptr_ pointer and register with unbounded min value is not allowed | 62 | __free_slab; __isolate_free_page; __p4d_alloc |
| loading | R1 type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_, percpu_ptr_or_null_, percpu_rcu_ptr_or_null_, percpu_trusted_ptr_or_null_, percpu_untrusted_ptr_or_null_, percpu_untrusted_mem, rdonly_percpu_untrusted_mem | 56 | __napi_busy_loop; __sk_free; aa_create_aafs |
| loading | invalid access to memory, mem_size=1 off=0 size=8 | 56 | aa_put_buffer; ebpfos_kop_in16_emit_x86; ebpfos_kop_in32_emit_x86 |
| loading | recursive call from __nla_validate_parse() to __nla_validate_parse() | 56 | __nla_parse; __nla_validate; __nla_validate_parse |
| loading | R4 invalid mem access 'scalar' | 49 | __attach_to_pi_owner; __bitmap_shift_right; __register_btf_kfunc_id_set |
| loading | R1 invalid mem access 'untrusted_ptr_or_null_' | 47 | __bpf_free_used_maps; __netlink_kernel_create; __remove_instance |
| loading | R9 invalid mem access 'scalar' | 45 | __es_remove_extent; __rcu_free_sheaf_prepare; __sys_bind |
| loading | R1 invalid mem access 'rcu_untrusted_ptr_or_null_' | 44 | audit_get_sk; bpf_sk_storage_clone; datagram_poll_queue |
| loading | math between mem pointer and register with unbounded min value is not allowed | 44 | __bpf_array_map_seq_show; __copy_xstate_to_uabi_buf; __gup_longterm_locked |
| loading | R2 32-bit pointer arithmetic prohibited | 43 | __genradix_free; __neigh_fill_info; __page_frag_cache_refill |
| loading | sleepable global function do_getname() called in non-sleepable prog | 42 | __getname_maybe_null; __x64_sys_chdir; __x64_sys_chroot |
| loading | value -17179869184 makes rdonly_mem pointer be out of bounds | 42 | __css_rstat_updated; active_load_balance_cpu_stop; arch_scale_cpu_capacity |
| loading | invalid func unknown#1072 | 41 | __bpf_map_area_alloc; __get_user_pages; __get_vm_area_node |
| loading | math between ptr_or_null_ pointer and register with unbounded min value is not allowed | 41 | __d_lookup; __d_lookup_rcu_op_compare; __d_rehash |
| loading | R3 invalid mem access 'rcu_ptr_or_null_' | 40 | __begin_current_label_crit_section; __begin_current_label_crit_section.23357; __netif_receive_skb_core |
| loading | value -2147483648 makes mem pointer be out of bounds | 39 | __d_path; __sprint_symbol; aa_print_debug_params |
| loading | value -2147483648 makes mem_or_null pointer be out of bounds | 38 | __copy_instruction; __set_print_fmt; anon_inodefs_dname |
| loading | value -17179869184 makes trusted_ptr_ pointer be out of bounds | 37 | __label_remove; __reuseport_detach_closed_sock; __zone_watermark_ok |
| loading | R1 32-bit pointer arithmetic prohibited | 34 | __ip_options_compile; __mt_destroy; __skb_vlan_pop |
| loading | R3 invalid mem access 'ptr_or_null_' | 33 | __blk_mq_get_tag; __ext4_ext_check; __initstub__kmod_binfmt_elf__485_2142_init_elf_binfmt1 |
| loading | R6 invalid mem access 'trusted_ptr_or_null_' | 32 | __free_rcu; __rhashtable_init_noprof; __tcp_sock_set_cork |
| loading | R1 invalid mem access 'trusted_ptr_or_null_' | 31 | __bpf_list_add; __ip_append_data; __vma_start_exclude_readers |
| loading | R2 unbounded memory access, make sure to bounds check any such access | 31 | __register_nmi_handler; __vmap_pages_range_noflush; alarm_forward_now |
| loading | R8 invalid mem access 'rcu_ptr_or_null_' | 31 | __f_setown; __inet_insert_ifa; __x64_sys_dup2 |
| loading | R2 max value is outside of the allowed memory range | 30 | __initstub__kmod_cacheinfo__343_820_cache_ap_registerearly; __p4_pmu_enable_event; __pci_reset_function_locked |
| loading | value -17179869184 makes ptr_ pointer be out of bounds | 30 | __account_obj_stock; aa_labelset_destroy; amd_get_event_constraints |
| loading | R5 invalid mem access 'ptr_or_null_' | 29 | __audit_mq_open; __hw_addr_list_snapshot; acpi_ns_remove_node |
| loading | R5 invalid mem access 'scalar' | 29 | __early_make_pgtable; __xdp_return; bpf_get_current_comm |
| loading | invalid func unknown#2048 | 29 | __kfifo_to_user; __kfifo_to_user_r; __x64_sys_mincore |
| loading | value -17179869184 makes percpu_ptr_ pointer be out of bounds | 27 | __bpf_local_storage_insert_cache; __bpf_ringbuf_reserve; __common_interrupt |
| loading | R4 invalid mem access 'rcu_ptr_or_null_' | 25 | __first_packet_length; __neigh_for_each_release; __sched_setscheduler |
| loading | math between trusted_ptr_ pointer and 7046029254386353131 is not allowed | 25 | __flush_work; __wait_on_freeing_inode; assign_work |
| loading | value -2147483648 makes trusted_ptr_ pointer be out of bounds | 25 | __acpi_device_uevent_modalias; __static_call_init; apply_alternatives |
| loading | R0 invalid mem access 'ptr_or_null_' | 24 | __audit_mq_sendrecv; __tty_insert_flip_string_flags; __update_idle_core |
| loading | R1 is ptr_inode invalid negative access: off=-140 | 24 | __ext4_mark_inode_dirty; ext4_clear_inode_es; ext4_convert_inline_data |
| loading | R6 invalid mem access 'rcu_ptr_or_null_' | 24 | __fget_files; __neigh_ifdown; __netlink_lookup |
| loading | R1 is ptr_fc_log invalid variable offset: off=16, var_off=(0x0; 0x38) | 23 | cgroup1_parse_param; cgroup1_reconfigure; check_cgroupfs_options |
| loading | R1 unbounded memory access, make sure to bounds check any such access | 23 | __pci_config_acs; alarm_try_to_cancel; alarmtimer_fired |
| loading | R6 invalid mem access 'ptr_or_null_' | 23 | __icmp_send; bdev_release; blk_map_iter_next |
| loading | R8 invalid mem access 'ptr_or_null_' | 23 | __netif_mp_close_rxq; aa_str_perms; acpi_rs_match_vendor_resource |
| loading | R9 invalid mem access 'rcu_ptr_or_null_' | 23 | __inet_bhash2_update_saddr; __netlink_change_ngroups; __x64_sys_getresgid |
| loading | R1 type=scalar expected=fp | 22 | __import_iovec; __kernfs_iattrs; __kernfs_remove |
| loading | R3 max value is outside of the allowed memory range | 22 | __sha256_final; acpi_ds_build_internal_object; acpi_ps_append_arg |
| loading | R3 unbounded memory access, make sure to bounds check any such access | 22 | __acpi_get_override_irq; aa_path_name; alarm_expires_remaining |
| loading | R4 invalid mem access 'mem_or_null' | 22 | __bpf_get_task_stack; __bpf_skb_load_bytes; __sha256_update |
| loading | math between trusted_ptr_ pointer and 8224014511697361600 is not allowed | 22 | __sync_dirty_buffer; __xattr_check_inode; bh_uptodate_or_lock |
| loading | same insn cannot be used with different pointers (ptr_ vs trusted_ptr_) | 22 | __pwq_activate_work; __request_resource; __rt_mutex_start_proxy_lock |
| loading | value -154618822656 makes rdonly_mem pointer be out of bounds | 21 | __eoi_ioapic_pin; __ioapic_write_entry; alloc_ioapic_saved_registers |
| loading | R12 invalid mem access 'scalar' | 20 | __x64_sys_fanotify_mark; aa_unix_accept_perm; acpi_ex_data_table_space_handler |
| loading | R2 invalid mem access 'rcu_untrusted_ptr_or_null_' | 19 | dequeue_task_rt; do_sched_yield; fib6_check_nexthop |
| loading | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | 19 | cpu_show_common; cpu_show_gds; cpu_show_indirect_target_selection |
| loading | value -17179869184 makes rdonly_trusted_ptr_ pointer be out of bounds | 19 | __pci_set_power_state; audit_match_class; audit_register_class |
| loading | R5 invalid mem access 'rcu_ptr_or_null_' | 18 | __find_kallsyms_symbol_value; __inet_hash_connect; __ip_mc_join_group |
| loading | R6 invalid mem access 'mem_or_null' | 18 | __bpf_getsockopt; __build_skb_around; __kprobe_event_gen_cmd_start |
| loading | R7 invalid mem access 'ptr_or_null_' | 18 | __detach_global_ctx_data; __x64_sys_getcwd; blk_register_queue |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs ptr_) | 18 | __release_region; acpi_ns_attach_data; acpi_ns_install_node |
| loading | arg#0 has unsupported set of tags | 17 | bpf_ebpfos_x86_buffer_fault_load16; bpf_ebpfos_x86_buffer_fault_load16_address_seed; bpf_ebpfos_x86_buffer_fault_load32 |
| loading | invalid access to memory, mem_size=536 off=-144 size=8 | 17 | ext4_clear_blocks; ext4_clu_mapped; ext4_delete_entry |
| loading | value -17179869184 makes mem pointer be out of bounds | 17 | __aa_label_next_not_in_set; __vec_find; aa_getprocattr |
| loading | R4 invalid mem access 'ptr_or_null_' | 16 | __clocksource_select; __perf_event_set_bpf_prog; __sk_mem_reduce_allocated |
| loading | R7 invalid mem access 'rcu_ptr_or_null_' | 16 | __put_unused_fd; __sys_setfsgid; __sys_setfsuid |
| loading | invalid size of register spill | 16 | acpi_ut_acquire_mutex; bpf_test_run_xdp_live; devtmpfs_init |
| loading | same insn cannot be used with different pointers (trusted_ptr_or_null_ vs trusted_ptr_) | 16 | __hw_addr_del_entry; __simple_recursive_removal; __sk_receive_skb |
| loading | R1 max value is outside of the allowed memory range | 15 | __bitmap_clear; __bitmap_set; __tick_broadcast_oneshot_control |
| loading | R2 invalid mem access 'untrusted_ptr_or_null_' | 15 | __generic_remap_file_range_prep; __serial8250_isa_init_ports; acpi_ns_delete_namespace_by_owner |
| loading | R2 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 15 | __x64_sys_memfd_create; bpf_iter_attach_task; copy_pid_ns |
| loading | access beyond struct list_head at off 52 size 4 | 15 | __page_pool_alloc_page_order; anon_pipe_put_page; generic_pipe_buf_get |
| loading | R2 invalid mem access 'trusted_ptr_or_null_' | 14 | acpi_ds_obj_stack_pop; bpf_core_parse_spec; ext4_read_inline_dir |
| loading | R9 invalid mem access 'ptr_or_null_' | 14 | acpi_tb_copy_dsdt; bio_seg_gap; btf_ctx_access |
| loading | invalid access to memory, mem_size=1 off=0 size=2 | 14 | ebpfos_kop_load32_emit_x86; ebpfos_kop_pushf64_emit_x86; ebpfos_kop_read_selector_cs_emit_x86 |
| loading | invalid access to memory, mem_size=4 off=4 size=4 | 14 | __pci_size_bars; acpi_bus_init; acpi_osc_handshake |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs untrusted_ptr_) | 14 | __x64_sys_get_robust_list; aa_setup_dfa_engine; acpi_ut_walk_package_tree |
| loading | R1 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 13 | adjust_ptr_min_max_vals; check_buffer_size_reg; check_kfunc_mem_size_reg |
| loading | R1 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 13 | __task_pid_nr_ns; __x64_sys_reboot; bpf_task_from_vpid |
| loading | invalid access to memory, mem_size=1 off=4 size=1 | 13 | acpi_ut_get_expected_return_types; ebpfos_kop_clflush_emit_x86; ebpfos_kop_current_task_emit_x86 |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | 13 | __ns_ref_active_get; __ns_ref_active_put; apparmor_current_getlsmprop_subj |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs trusted_ptr_or_null_) | 13 | __btf_struct_show; __percpu_counter_init_many; acpi_pci_link_check_possible |
| loading | value -137438953472 makes ptr_or_null_ pointer be out of bounds | 13 | __list_lru_walk_one; list_lru_add; list_lru_count_node |
| loading | R7 invalid mem access 'trusted_ptr_or_null_' | 12 | bdi_set_strict_limit; bpf_async_update_prog_callback; ext4_fallocate |
| loading | access beyond struct kref at off 0 size 8 | 12 | file_tty_write; tty_ioctl; tty_ldisc_flush |
| loading | arg#0 expected pointer to stack or const struct bpf_dynptr | 12 | __bpf_dynptr_data; __bpf_dynptr_data_rw; bpf_copy_from_user_dynptr |
| loading | R1 is ptr_fwnode_handle invalid negative access: off=-8 | 11 | acpi_attr_is_visible; acpi_ged_request_interrupt; acpi_index_show |
| loading | R2 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 11 | collapse_large_pages; copy_page_range; do_swap_page |
| loading | R3 32-bit pointer arithmetic prohibited | 11 | __skb_flow_dissect; arch_prepare_optimized_kprobe; ext4_mb_complex_scan_group |
| loading | R3 invalid mem access 'untrusted_ptr_or_null_' | 11 | __read_extent_tree_block; __tcp_get_metrics; address_read_file |
| loading | R8 invalid mem access 'mem_or_null' | 11 | btf_verifier_log_member; copy_remote_vm_str; match_to_cmd |
| loading | dereference of modified percpu_ptr_or_null_ ptr R1 off=8 disallowed | 11 | blk_mq_dispatch_queue_requests; blk_mq_run_work_fn; blk_mq_submit_bio |
| loading | invalid access to map value, value_size=7 off=7 size=1 | 11 | perf_trace_dma_alloc_class; perf_trace_dma_free_class; perf_trace_dma_map |
| loading | program must be sleepable to call sleepable kfunc strncpy_from_user | 11 | __x64_sys_prctl; bpf_copy_from_user_str; bpf_raw_tp_link_attach |
| loading | same insn cannot be used with different pointers (ptr_or_null_ vs trusted_ptr_) | 11 | __bpf_prog_dev_bound_init; __clocksource_register_scale; __ww_mutex_die |
| loading | R0 invalid mem access 'untrusted_ptr_or_null_' | 10 | acpi_ut_mutex_initialize; e820__memory_setup; e820__memory_setup_extended |
| loading | R2 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 10 | bpf_ipv4_fib_lookup; dev_get_by_index; fib_check_nh |
| loading | R4 invalid mem access 'untrusted_ptr_or_null_' | 10 | __e820__mapped_all; __ext4_handle_dirty_metadata; __ext4_journal_start_reserved |
| loading | R6 is ptr_inode invalid negative access: off=-40 | 10 | ext4_append; ext4_collapse_range; ext4_ext_truncate |
| loading | R8 invalid mem access 'trusted_ptr_or_null_' | 10 | __d_move; __rb_erase_color; __rb_insert_augmented |
| loading | invalid access to memory, mem_size=12 off=12 size=4 | 10 | bpf_core_composites_match; bpf_local_storage_map_check_btf; btf_decl_tag_log |
| loading | invalid func unknown#2832 | 10 | exc_alignment_check; exc_bounds; exc_coproc_segment_overrun |
| loading | program must be sleepable to call sleepable kfunc check_zeroed_user | 10 | __x64_sys_file_setattr; __x64_sys_getxattrat; __x64_sys_listns |
| loading | recursive call from __btf_int_word_field() to __btf_int_word_field() | 10 | __btf_int_word_field; btf_int_word_field; check_helper_call |
| loading | R2 min value is negative, either use unsigned index or do a if (index >=0) check. | 9 | __reserve_bp_slot; apic_update_irq_cfg; cpu_idle_poll |
| loading | R3 invalid mem access 'btf_func_or_null' | 9 | aa_bind_mount; aa_move_mount; aa_new_mount |
| loading | R3 is ptr_root_domain invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 9 | dequeue_pushable_dl_task; dequeue_pushable_task; enqueue_pushable_task |
| loading | R5 invalid mem access 'mem_or_null' | 9 | __bpf_xdp_store_bytes; __hmac_sha256_preparekey; acpi_ut_copy_isimple_to_esimple |
| loading | R6 invalid mem access 'untrusted_ptr_or_null_' | 9 | acpi_ps_parse_aml; backing_file_open; backing_tmpfile_open |
| loading | cannot spill pointers to stack into stack frame of the caller | 9 | bio_await; bio_submit_or_kill; blk_execute_rq |
| loading | invalid access to memory, mem_size=1 off=32 size=8 | 9 | buffer_fault_load16_emit; buffer_fault_load32_emit; buffer_fault_load64_emit |
| loading | invalid func unknown#2144 | 9 | __early_set_fixmap; __percpu_ref_switch_mode; __static_call_update_early |
| loading | invalid read from stack R2 off=0 size=1 | 9 | native_kop_nop_size; netdev_port_same_parent_id; ovl_create_temp |
| loading | math between rdonly_mem pointer and register with unbounded min value is not allowed | 9 | acpi_rs_create_pci_routing_table; ethtool_rxfh_can_resize; gid_m_start |
| loading | R2 pointer \|= pointer prohibited | 8 | __initstub__kmod_init__343_51_pci_arch_init3; __trace_trigger_soft_disabled; kernel_can_power_off |
| loading | R3 invalid mem access 'trusted_ptr_or_null_' | 8 | __perf_tp_event_target_task; check_special_kfunc; event_pid_write |
| loading | R3 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 8 | bpf_explored_state; check_func_call; check_return_code |
| loading | R5 invalid mem access 'trusted_ptr_or_null_' | 8 | __dequeue_signal; arch_dup_task_struct; cg_skb_is_valid_access |
| loading | R7 invalid mem access 'untrusted_btf_func_or_null' | 8 | bpf_xdp_link_attach; dev_ifsioc; dev_ioctl |
| loading | R7 unbounded memory access, make sure to bounds check any such access | 8 | alarm_start; dev_xdp_install; early_serial_setup |
| loading | invalid access to memory, mem_size=1 off=2 size=1 | 8 | ebpfos_kop_frame_address0_emit_x86; ebpfos_kop_native_argument6_emit_x86; ebpfos_kop_read_cr0_emit_x86 |
| loading | invalid access to memory, mem_size=104 off=104 size=8 | 8 | __aa_transition_rlimits; aa_af_perm; aa_capable |
| loading | invalid func unknown#440 | 8 | __bad_area_nosemaphore; amd_pmu_v2_snapshot_branch_stack; bad_area_nosemaphore |
| loading | math between trusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 8 | __free_one_page; folio_add_pin; gup_put_folio |
| loading | recursive call from replace() to resize() | 8 | fib_insert_alias; fib_remove_alias; fib_table_delete |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs fp) | 8 | devres_release_all; devres_release_group; ip_list_rcv |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs trusted_ptr_) | 8 | __netdev_adjacent_dev_unlink_neighbour; __pci_read_msi_msg; arp_req_get |
| loading | value -137438953472 makes trusted_ptr_or_null_ pointer be out of bounds | 8 | pci_assign_resource; pci_claim_resource; pci_reassign_resource |
| loading | value -1374389534720 makes ptr_ pointer be out of bounds | 8 | print_other_cpu_stall; rcu_check_boost_fail; rcu_dump_cpu_stacks |
| loading | value -326417514496 makes ptr_or_null_ pointer be out of bounds | 8 | bpf_clear_insn_aux_data; bpf_is_state_visited; bpf_kfunc_stack_access_bytes |
| loading | value -34359738368 makes ptr_or_null_ pointer be out of bounds | 8 | bpf_find_linfo; cpudl_clear; cpudl_heapify_up |
| loading | value -34359738368 makes rdonly_mem pointer be out of bounds | 8 | __pskb_trim_head; cpu_init_replace_early_idt; idt_setup_early_pf |
| loading | value -68719476736 makes ptr_or_null_ pointer be out of bounds | 8 | __intel_shared_reg_get_constraints; intel_put_event_constraints; pcpu_alloc_area |
| loading | value -68719476736 makes trusted_ptr_ pointer be out of bounds | 8 | __sk_msg_free; __sk_msg_free_partial; acpi_power_transition |
| loading | R0 32-bit pointer arithmetic prohibited | 7 | __free_frozen_pages; bpf_fentry_test4; bpf_fentry_test5 |
| loading | R0 invalid mem access 'mem_or_null' | 7 | acpi_table_show; ebpfos_kop_atomic32_emit_x86; execmem_fill_trapping_insns |
| loading | R0 unbounded memory access, make sure to bounds check any such access | 7 | blake2s_final; seq_put_decimal_ull_width; show_sb_opts |
| loading | R1 pointer += pointer prohibited | 7 | __bread_gfp; __breadahead; copy_to_sockptr_offset |
| loading | R1 pointer arithmetic with >>= operator prohibited | 7 | __ipv4_neigh_lookup; check_hw_exists; d_alloc_parallel |
| loading | R2 bitwise operator \|= on pointer prohibited | 7 | __mutex_lock; __mutex_lock_interruptible_slowpath; __mutex_lock_killable_slowpath |
| loading | R2 invalid mem access 'mem_or_null' | 7 | _get_random_bytes; acpi_parse_entries_array; audit_find_rule |
| loading | R6 invalid mem access 'rcu_untrusted_ptr_or_null_' | 7 | cgroup_kill_write; enqueue_task_fair; get_push_task |
| loading | R8 invalid mem access 'rcu_untrusted_ptr_or_null_' | 7 | __schedule; cgroup_freeze; sched_tick |
| loading | R8 unbounded memory access, make sure to bounds check any such access | 7 | base64_decode; copy_strings_kernel; dname_to_vma_addr |
| loading | arg#1 reference type('UNKNOWN (anon)') candidate matching error: -22 | 7 | audit_cb.23196; audit_cb.23312; audit_cb.23418 |
| loading | invalid access to memory, mem_size=1 off=16 size=8 | 7 | ebpfos_kop_cpuid_emit_x86; movzx16rm8_emit; movzx32rm16_emit |
| loading | invalid access to memory, mem_size=1 off=6 size=1 | 7 | __trace_find_cmdline; ebpfos_kop_local_add64_emit_x86; ebpfos_kop_local_cmpxchg64_emit_x86 |
| loading | invalid access to memory, mem_size=2 off=2 size=1 | 7 | __static_call_transform; acpi_ex_get_name_string; acpi_ns_lookup |
| loading | invalid access to memory, mem_size=9 off=9 size=1 | 7 | acpi_ev_install_handler; acpi_ev_reg_run; acpi_get_object_info |
| loading | invalid func unknown#1240 | 7 | __purge_vmap_area_lazy; __x64_sys_process_madvise; _vm_unmap_aliases |
| loading | invalid func unknown#880 | 7 | cpu_init; exc_int3; fpu__init_cpu |
| loading | invalid read from stack R1 off=0 size=1 | 7 | devt_from_devname; event_enable_read; nla_put_ifalias |
| loading | same insn cannot be used with different pointers (fp vs trusted_ptr_) | 7 | __assign_resources_sorted; __blk_flush_plug; acpi_device_update_power |
| loading | sleepable global function __htab_map_lookup_and_delete_batch() called in non-sleepable prog | 7 | htab_lru_map_lookup_and_delete_batch; htab_lru_percpu_map_lookup_and_delete_batch; htab_lru_percpu_map_lookup_batch |
| loading | value -51539607552 makes ptr_or_null_ pointer be out of bounds | 7 | __swiotlb_tbl_unmap_single; acquire_reference_state; memblock_insert_region |
| loading | R1 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 6 | folio_walk_start; mm_find_pmd; mmap_action_complete |
| loading | R1 is ptr_inode invalid negative access: off=-143 | 6 | __ext4_add_entry; __ext4_unlink; add_dirent_to_buf |
| loading | R12 invalid mem access 'rcu_ptr_or_null_' | 6 | __bpf_offload_dev_netdev_register; __migrate_task; ext4_has_free_clusters |
| loading | R2 is ptr_inode invalid negative access: off=-656 | 6 | __filemap_get_folio_mpol; do_dentry_open; do_writepages |
| loading | R2 is ptr_list_head invalid negative access: off=-16 | 6 | netdev_master_upper_dev_get_rcu; put_master_ifindex; rtnl_have_link_slave_info |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 6 | intel_pmu_disable_event; p4_pmu_enable_event; perf_clear_dirty_counters |
| loading | R3 pointer arithmetic with >>= operator prohibited | 6 | __arch_prepare_bpf_trampoline; __ipv4_neigh_lookup_noref; cgroup_init |
| loading | R4 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 6 | __tracing_resize_ring_buffer; ring_buffer_empty_cpu; ring_buffer_map |
| loading | R7 invalid mem access 'mem_or_null' | 6 | __kfifo_out; __kfifo_out_peek; filldir |
| loading | R9 32-bit pointer arithmetic prohibited | 6 | __udp4_lib_err_encap; ext4_try_to_trim_range; icmp_ext_append |
| loading | cannot access ptr member name with moff 0 in struct aa_policy with off 0 size 4 | 6 | __aa_create_ns; aa_alloc_root_ns; aa_free_root_ns |
| loading | invalid access to memory, mem_size=1 off=7 size=4 | 6 | percpu_area_regstore16_emit; percpu_area_regstore64_emit; percpu_area_regstore8_emit |
| loading | invalid access to memory, mem_size=1 off=8 size=8 | 6 | __func_get_name; ntstore32_emit; ntstore64_emit |
| loading | invalid access to memory, mem_size=352 off=352 size=8 | 6 | __aa_path_perm; aa_profile_af_perm; aa_profile_ns_perm |
| loading | invalid access to memory, mem_size=72 off=72 size=8 | 6 | acpi_data_show; flush_bufs; free_buf |
| loading | invalid write to stack R2 off=0 size=8 | 6 | __netdev_has_upper_dev; aa_pivotroot; netdev_has_upper_dev |
| loading | kernel function folio_mark_dirty args#0 expected pointer to STRUCT folio but R1 has a pointer to STRUCT list_head | 6 | __bio_release_pages; bio_set_pages_dirty; block_page_mkwrite |
| loading | math between trusted_ptr_or_null_ pointer and 7046029254386353131 is not allowed | 6 | folio_wait_bit_common; folio_wake_bit; iomap_dio_complete |
| loading | math between trusted_ptr_or_null_ pointer and 8224014511697361600 is not allowed | 6 | ext4_xattr_release_block; jbd2_journal_release_jbd_inode; tasklet_clear_sched |
| loading | recursive call from native_pointer_word() to native_pointer_word() | 6 | btf_native_pointer_word; btf_native_record_ro_size; btf_native_value_storage |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs ptr_or_null_) | 6 | bpf_prog_disassoc_struct_ops; bpf_tracing_prog_attach; iomap_iter |
| loading | value -2147483648 makes fp pointer be out of bounds | 6 | acpi_sleep_init; dbg_pnp_show_option; kernel_bind |
| loading | value -274877906944 makes ptr_or_null_ pointer be out of bounds | 6 | destroy_if_dynptr_stack_slot; invalidate_dynptr; msdos_partition |
| loading | value -34359738368 makes percpu_ptr_or_null_ pointer be out of bounds | 6 | __srcu_read_unlock; console_lock_spinning_disable_and_check; console_srcu_read_unlock |
| loading | value -34359738368 makes trusted_ptr_ pointer be out of bounds | 6 | ext4_mb_discard_lg_preallocations; free_frozen_page_commit; free_pcppages_bulk |
| loading | value -51539607552 makes rdonly_mem pointer be out of bounds | 6 | apply_microcode_amd; collect_cpu_info_amd; microcode_bsp_resume |
| loading | value -8589934592 makes trusted_ptr_ pointer be out of bounds | 6 | amd_pmu_addr_offset; btf_field_iter_next; hvc_alloc |
| loading | R0 bitwise operator \|= on pointer prohibited | 5 | down_read; down_read_interruptible; down_read_killable |
| loading | R1 is ptr_hlist_node invalid negative access: off=-40 | 5 | console_resume_all; console_suspend_all; get_init_console_seq |
| loading | R1 pointer arithmetic with <<= operator prohibited | 5 | bit_waitqueue; out_of_line_wait_on_bit; out_of_line_wait_on_bit_lock |
| loading | R12 32-bit pointer arithmetic prohibited | 5 | __ioread64_lo_hi; __ioread64be_hi_lo; __iowrite64_lo_hi |
| loading | R12 invalid mem access 'mem_or_null' | 5 | bpf_obj_name_cpy; ebpfos_kop_atomic64_emit_x86; memcpy_and_pad |
| loading | R12 invalid mem access 'ptr_or_null_' | 5 | acpi_hw_get_gpe_block_status; acpi_hw_get_gpe_status; bio_will_gap |
| loading | R12 invalid mem access 'trusted_ptr_or_null_' | 5 | __ip_make_skb; memblock_add_range; ovl_nlink_end |
| loading | R2 is ptr_ext4_ext_path invalid variable offset: off=16, var_off=(0x0; 0x3ffff0) | 5 | ext4_ext_clear_bb; ext4_ext_replay_set_iblocks; ext4_ext_replay_shrink_inode |
| loading | R2 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 5 | ring_buffer_alloc_read_page; ring_buffer_lock_reserve; ring_buffer_read_start |
| loading | R2 pointer arithmetic with >>= operator prohibited | 5 | __free_pages_ok; __free_pages_prepare; free_pages_prepare |
| loading | R3 is ptr_list_head invalid negative access: off=-14 | 5 | __netdev_adjacent_dev_insert; __netdev_upper_dev_link; failover_slave_register |
| loading | R3 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 5 | copy_process; loadavg_proc_show; pid_vnr |
| loading | R4 invalid mem access 'trusted_ptr_or_null_' | 5 | __pci_read_base; __queue_work; bpf_sk_storage_diag_put |
| loading | R5 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 5 | check_map_access; check_resource_leak; check_stack_write |
| loading | R6 unbounded memory access, make sure to bounds check any such access | 5 | __smpboot_create_thread; cacheinfo_cpu_online; ntp_adjtimex |
| loading | R7 32-bit pointer arithmetic prohibited | 5 | bio_add_vmalloc_chunk; ext4_mb_seq_groups_show; free_unref_folios |
| loading | R8 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 5 | __init_extra_mapping; alloc_new_pud; vmemmap_pgd_populate |
| loading | R9 invalid mem access 'trusted_ptr_or_null_' | 5 | bpf_jit_subprogs; btf_repeat_fields; build_change_hat |
| loading | access beyond struct inode at off 552 size 8 | 5 | ovl_copy_up_end; ovl_copy_up_start; ovl_llseek |
| loading | access beyond struct sock at off 752 size 8 | 5 | __unix_dgram_recvmsg; unix_bpf_recvmsg; unix_read_skb |
| loading | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | 5 | bio_free_folios; bio_iov_iter_unbounce; ext4_evict_ea_inode |
| loading | invalid access to memory, mem_size=16 off=16 size=1 | 5 | __ip_options_echo; acpi_ut_verify_cdat_checksum; ext4_xattr_list_entries |
| loading | invalid access to memory, mem_size=16 off=16 size=8 | 5 | __perf_read_group_add; acpi_ex_system_memory_space_handler; drop_collected_paths |
| loading | invalid access to memory, mem_size=32 off=32 size=8 | 5 | copy_text_view; init_kprobes; property_entry_free_data |
| loading | invalid access to memory, mem_size=4 off=4 size=1 | 5 | btf_pointer_flags; gen_new_estimator; nla_memcpy |
| loading | invalid func unknown#1952 | 5 | exc_coprocessor_error; exc_simd_coprocessor_error; exc_spurious_interrupt_bug |
| loading | math between mem_or_null pointer and 7046029254386353131 is not allowed | 5 | __var_waitqueue; alloc_ucounts; get_kprobe |
| loading | same insn cannot be used with different pointers (fp vs ptr_) | 5 | __down_common; barn_shrink; blk_mq_remove_hw_queues_cpuhp |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs ptr_) | 5 | __release_sock; acpi_ds_load2_begin_op; acpi_ns_root_initialize |
| loading | value -1683627180032 makes rdonly_mem pointer be out of bounds | 5 | serial8250_get_port; serial8250_resume_port; serial8250_setup_port |
| loading | value -2147483648 makes rdonly_mem pointer be out of bounds | 5 | cmp_ex_sort; ext4_fc_replay; ext4_mark_iloc_dirty |
| loading | value -85899345920 makes rdonly_mem pointer be out of bounds | 5 | __cpuhp_invoke_callback_range; __cpuhp_state_add_instance_cpuslocked; cpuhp_invoke_callback |
| loading | variable percpu_ptr_or_null_ access var_off=(0x0; 0x1ffffffff) disallowed | 5 | __dec_node_state; __inc_node_state; __mod_node_page_state |
| loading | R0 invalid mem access 'rcu_ptr_or_null_' | 4 | aa_unpack; audit_iface; cgroup_path_ns_locked |
| loading | R0 is ptr_pmu invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 4 | __grt_latency_data; arl_h_latency_data; cmt_latency_data |
| loading | R1 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 4 | __dev_get_by_index; bpf_map_offload_map_alloc; dev_get_by_index_rcu |
| loading | R1 is ptr_list_head invalid negative access: off=-15 | 4 | __kmem_cache_shrink; __kmem_cache_shutdown; netdev_adjacent_change_prepare |
| loading | R1 is ptr_ucounts invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 4 | dec_rlimit_ucounts; do_dec_rlimit_put_ucounts; inc_rlimit_get_ucounts |
| loading | R1 must be a rcu pointer | 4 | bpf_task_from_pid; bpf_task_work_schedule; bpf_task_work_schedule_resume |
| loading | R2 is ptr_bpf_map invalid variable offset: off=304, var_off=(0x0; 0x7fffffff8) | 4 | array_map_update_elem; bpf_fd_array_map_update_elem; bpf_tail_call_direct_fixup |
| loading | R2 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 4 | adjust_reg_min_max_vals; check_ctx_access; loop_flag_is_zero |
| loading | R2 is ptr_inode invalid negative access: off=-32 | 4 | ovl_cache_put; ovl_dir_llseek; ovl_dir_release |
| loading | R2 type=scalar expected=fp | 4 | _copy_from_user; copy_from_user_nmi; copy_from_user_nofault |
| loading | R3 is ptr_inode invalid negative access: off=-656 | 4 | __folio_start_writeback; file_ra_state_init; filemap_writeback |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 4 | ring_buffer_map_get_reader; ring_buffer_read_page; ring_buffer_reset_cpu |
| loading | R3 min value is negative, either use unsigned index or do a if (index >=0) check. | 4 | __show_mem; ext4_mark_bitmap_end; native_send_call_func_ipi |
| loading | R4 unbounded memory access, make sure to bounds check any such access | 4 | __blk_mq_alloc_requests; blk_mq_sched_bio_merge; iter_active_depths_differ |
| loading | R5 is ptr_rb_node invalid negative access: off=-16 | 4 | __enqueue_entity; insert_vmap_area_augment; va_alloc |
| loading | R6 is ptr_inode invalid negative access: off=-32 | 4 | proc_sys_make_inode; shmem_get_inode; shmem_mknod |
| loading | R7 invalid mem access 'untrusted_ptr_or_null_' | 4 | ext4_setup_system_zone; find_vmap_area; kern_sys_bpf |
| loading | R7 is ptr_hlist_node invalid negative access: off=-40 | 4 | __initstub__kmod_printk__563_4465_printk_late_init7; console_force_preferred_locked; printk_kthreads_shutdown |
| loading | R8 invalid mem access 'untrusted_ptr_or_null_' | 4 | __x64_sys_close_range; trace_raw_data; trace_stack_print |
| loading | R8 min value is negative, either use unsigned index or do a if (index >=0) check. | 4 | bitmap_cut; unit_free; univ8250_console_setup |
| loading | R9 max value is outside of the allowed memory range | 4 | kernel_ident_mapping_init; phys_pmd_init; phys_pte_init |
| loading | R9 unbounded memory access, make sure to bounds check any such access | 4 | ioapic_resume; percpu_counter_cpu_dead; populate_cand_cache |
| loading | access beyond struct device at off 824 size 8 | 4 | gro_flush_timeout_store; napi_defer_hard_irqs_store; netdev_lock_store |
| loading | access beyond struct list_head at off 32 size 4 | 4 | flow_indr_dev_register; flow_indr_dev_unregister; mb_cache_destroy |
| loading | access beyond struct spinlock at off 0 size 8 | 4 | __split_vma; __x64_sys_msync; copy_vma |
| loading | dereference of modified percpu_ptr_ ptr R1 off=8 disallowed | 4 | find_get_block_common; lapic_online; page_alloc_cpu_dead |
| loading | invalid access to memory, mem_size=1 off=4 size=2 | 4 | ebpfos_kop_clflushopt_emit_x86; ebpfos_kop_cli_save_emit_x86; ebpfos_kop_clwb_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=40 size=8 | 4 | buffer_fault_load16_address_seed_emit; buffer_fault_load32_address_seed_emit; buffer_fault_load64_address_seed_emit |
| loading | invalid access to memory, mem_size=1 off=6 size=4 | 4 | percpu_area_regstore32_emit; percpu_area_xadd32_emit; percpu_regstore32_emit |
| loading | invalid access to memory, mem_size=24 off=24 size=8 | 4 | __get_xps_queue_idx; bpf_xdp_pull_data; longest_prefix_match |
| loading | invalid access to memory, mem_size=256 off=264 size=1 | 4 | kprobe_perf_func; kprobe_trace_func; kretprobe_perf_func |
| loading | invalid access to memory, mem_size=8 off=16 size=4 | 4 | __bpf_get_stackid; alloc_uid; find_user |
| loading | invalid access to memory, mem_size=8 off=24 size=8 | 4 | free_pids; rtnl_dev_get; rtnl_newlink_create |
| loading | invalid access to memory, mem_size=9216 off=9240 size=4 | 4 | acpi_ioapic_registered; mp_find_ioapic; mp_ioapic_registered |
| loading | invalid func unknown#1000 | 4 | __get_unmapped_area; __x64_sys_mremap; arch_get_unmapped_area_topdown |
| loading | invalid func unknown#2208 | 4 | __x64_sys_gettimeofday; ns_ioctl; raw_getsockopt |
| loading | invalid read from stack R2 off=0 size=8 | 4 | clean_bdev_aliases; mapping_try_invalidate; mpage_prepare_extent_to_map |
| loading | math between percpu_mem_or_null pointer and register with unbounded min value is not allowed | 4 | pcpu_copy_value; pcpu_init_value; snmp_fold_field |
| loading | math between ptr_or_null_ pointer and 17179869180 is not allowed | 4 | xas_create_range; xas_find; xas_find_conflict |
| loading | math between ptr_or_null_ pointer and 7046029254386353131 is not allowed | 4 | __initstub__kmod_ucount__191_362_user_namespace_sysctl_init4; bd_prepare_to_claim; fsnotify_sb_delete |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 8 | 4 | __fget_files_rcu; bpf_kptr_xchg; perf_event_pause |
| loading | same insn cannot be used with different pointers (rdonly_mem vs trusted_ptr_) | 4 | bio_endio; early_acpi_process_madt; ext4_load_tail_bh |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs untrusted_ptr_or_null_) | 4 | io_apic_init_mappings; iomap_bio_read_folio_range; virtqueue_reset_packed |
| loading | sleepable global function do_faccessat() called in non-sleepable prog | 4 | __x64_sys_access; __x64_sys_faccessat; __x64_sys_faccessat2 |
| loading | sleepable global function ethtool_rxnfc_copy_struct() called in non-sleepable prog | 4 | ethtool_get_rxfh_fields; ethtool_get_rxnfc; ethtool_set_rxfh_fields |
| loading | sleepable global function path_listxattrat() called in non-sleepable prog | 4 | __x64_sys_flistxattr; __x64_sys_listxattr; __x64_sys_listxattrat |
| loading | sleepable global function path_removexattrat() called in non-sleepable prog | 4 | __x64_sys_fremovexattr; __x64_sys_lremovexattr; __x64_sys_removexattr |
| loading | value -17179869184 makes ptr_or_null_ pointer be out of bounds | 4 | cgroup_apply_cftypes; check_map_kptr_access; rebind_subsystems |
| loading | value -2147483648 makes ptr_or_null_ pointer be out of bounds | 4 | complete_formation; ignore_event; print_array |
| loading | value -2302102470656 makes mem pointer be out of bounds | 4 | bpf_find_containing_subprog; bpf_subprog_returns_two_regs; native_subprog_result_type |
| loading | value -68719476736 makes rcu_ptr_or_null_ pointer be out of bounds | 4 | __tty_check_change; force_sig_info_to_task; kernel_sigaction |
| loading | variable percpu_ptr_or_null_ access var_off=(0x0; 0xffffffff) disallowed | 4 | __dec_zone_state; __inc_zone_state; __mod_zone_page_state |
| loading | R0 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 3 | __check_mem_access; check_map_access_type; maybe_fork_scalars |
| loading | R1 bitwise operator &= on pointer prohibited | 3 | __dequeue_entity; blk_rq_map_kern; pbus_select_window_for_type |
| loading | R1 invalid mem access 'mem_or_null' | 3 | bpf_task_work_cancel_and_free; gen_kill_estimator; unix_setsockopt |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=24, var_off=(0x0; 0x1fffffffe0) | 3 | acpi_ns_load_table; acpi_tb_delete_namespace_by_owner; acpi_tb_get_owner_id |
| loading | R1 is ptr_list_head invalid negative access: off=-8 | 3 | flow_block_cb_setup_simple; move_folios_to_lru; unlist_netdevice |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=176, var_off=(0x0; 0xffffffffc0) | 3 | netdev_queue_config; netdev_queue_config_validate; netdev_rx_queue_restart |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=184, var_off=(0x0; 0xffffffffc0) | 3 | netdev_queue_busy; netdev_queue_get_dma_dev; netif_rxq_is_leased |
| loading | R1 is ptr_uart_state invalid variable offset: off=0, var_off=(0x0; 0x1fffffffff0) | 3 | serial_core_unregister_port; uart_resume_port; uart_suspend_port |
| loading | R1 min value is negative, either use unsigned index or do a if (index >=0) check. | 3 | ip_options_rcv_srr; trace_options_core_read; xdp_build_skb_from_buff |
| loading | R1 pointer arithmetic on btf_func prohibited | 3 | backing_file_mmap; do_mmap; load_elf_binary |
| loading | R2 invalid mem access 'untrusted_btf_func_or_null' | 3 | tcp_rtx_queue_unlink_and_free; tcp_rtx_queue_unlink_and_free.33600; tcp_send_synack |
| loading | R2 is not a scalar | 3 | __apply_microcode; __apply_microcode_amd; perf_restore_debug_store |
| loading | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 3 | __set_cpus_allowed_ptr_locked; handle_percpu_devid_irq; tick_check_replacement |
| loading | R2 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 3 | __free_pages_core; free_reserved_page; has_managed_zone |
| loading | R2 tried to subtract pointer from scalar | 3 | clock_was_set; sched_init_dl_servers; tsc_store_and_check_tsc_adjust |
| loading | R3 bitwise operator \|= on pointer prohibited | 3 | ___d_drop; fanotify_handle_event; ww_mutex_trylock |
| loading | R3 invalid mem access 'rcu_untrusted_ptr_or_null_' | 3 | __bpf_sk_storage_map_seq_show; sk_tx_queue_get; unix_show_fdinfo |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x23000; 0xff8) | 3 | mlock_folio; mlock_new_folio; munlock_folio |
| loading | R3 is ptr_mmu_gather_batch invalid variable offset: off=16, var_off=(0x0; 0x7fffffff8) | 3 | __tlb_remove_folio_pages; __tlb_remove_folio_pages_size; __tlb_remove_page_size |
| loading | R3 is ptr_netdev_queue invalid variable offset: off=16, var_off=(0x0; 0xffffffffc0) | 3 | mq_dump_class; mq_dump_class_stats; mq_leaf |
| loading | R3 is ptr_rb_node invalid negative access: off=-24 | 3 | __mod_tree_insert; mod_tree_insert; module_section_image_register |
| loading | R3 is ptr_xa_node invalid variable offset: off=40, var_off=(0x0; 0x7f8) | 3 | __xas_next; __xas_prev; delete_node |
| loading | R4 invalid mem access 'rcu_untrusted_ptr_or_null_' | 3 | __cgroup_iter_seq_show; cgroup_iter_seq_show; cgroup_iter_seq_stop |
| loading | R4 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 3 | __vunmap_range_noflush; follow_pfnmap_start; free_pgd_range |
| loading | R4 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 3 | bpf_mark_chain_precision; find_prev_entry; mark_btf_func_reg_size |
| loading | R4 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 3 | get_pid_task; send_sigio; send_sigurg |
| loading | R5 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 3 | bpf_sk_storage_lookup; cgroup_storage_lookup; task_storage_lookup |
| loading | R5 max value is outside of the allowed memory range | 3 | acpi_install_method; acpi_ps_get_depth_next; ident_pmd_init |
| loading | R5 unbounded memory access, make sure to bounds check any such access | 3 | check_stack_access_within_bounds; ext4_orphan_file_block_trigger; install_unbound_pwq |
| loading | R6 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 3 | btf_struct_ids_match; btf_struct_store_access; btf_struct_walk |
| loading | R6 is ptr_hlist_node invalid negative access: off=-40 | 3 | __nbcon_atomic_flush_pending; nbcon_kthreads_wake; printk_kthreads_check_locked |
| loading | R6 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 3 | __read_end_io; mpage_read_end_io; mpage_write_end_io |
| loading | R6 is ptr_tk_fast invalid variable offset: off=8, var_off=(0x0; 0x38) | 3 | ktime_get_mono_fast_ns; ktime_get_raw_fast_ns; ktime_get_real_fast_ns |
| loading | R6 max value is outside of the allowed memory range | 3 | bpf_iter_bits_new; ext4_insert_dentry; irq_affinity_setup |
| loading | R7 invalid mem access 'rcu_untrusted_ptr_or_null_' | 3 | __resched_curr; nexthop_select_path; unix_accept |
| loading | R7 max value is outside of the allowed memory range | 3 | acpi_ut_validate_resource; ext4_xattr_inode_inc_ref_all; ident_pud_init |
| loading | R8 is ptr_list_head invalid negative access: off=-16 | 3 | audit_add_tree_rule; kill_rules; may_umount_tree |
| loading | R9 invalid mem access 'rcu_untrusted_ptr_or_null_' | 3 | balance_push; wakeup_preempt_fair; yield_task_fair |
| loading | arg#0 expected pointer to map value or allocated object | 3 | bpf_list_push_back_impl; bpf_list_push_front_impl; bpf_rbtree_add_impl |
| loading | arg#0 pointer type STRUCT perf_event must point to scalar, or struct with scalar | 3 | __pmu_ctx_sched_in; perf_mux_hrtimer_handler; visit_groups_merge |
| loading | arg#0 pointer type STRUCT xregs_state must point to scalar, or struct with scalar | 3 | intel_pmu_arch_lbr_read_xsave; intel_pmu_arch_lbr_xrstors; intel_pmu_arch_lbr_xsaves |
| loading | cannot access ptr member next with moff 0 in struct hlist_node with off 0 size 4 | 3 | arp_process; arp_req_set; parp_redo |
| loading | invalid access to memory, mem_size=1 off=-1 size=1 | 3 | earlycon_init; register_earlycon; repair_env_string |
| loading | invalid access to memory, mem_size=1 off=0 size=4 | 3 | disk_events_poll_msecs_show; ebpfos_kop_rdfsbase32_emit_x86; ebpfos_kop_return_address0_emit_x86 |
| loading | invalid access to memory, mem_size=12 off=16 size=4 | 3 | bpf_native_abi_plan; btf_enum_show; btf_func_proto_log |
| loading | invalid access to memory, mem_size=128 off=136 size=4 | 3 | fib_find_info; fib_info_hash_bucket; sock_init_data_uid |
| loading | invalid access to memory, mem_size=24 off=48 size=8 | 3 | entity_lag; requeue_delayed_entity; reweight_task_fair |
| loading | invalid access to memory, mem_size=288 off=288 size=8 | 3 | bpf_fd_reuseport_array_lookup_elem; reuseport_array_lookup_elem; ringbuf_map_mem_usage |
| loading | invalid access to memory, mem_size=3 off=3 size=1 | 3 | ip4_addr_string_sa; ip6_addr_string_sa; rtc_str |
| loading | invalid access to memory, mem_size=520 off=520 size=8 | 3 | bpf_mprog_pos_after; bpf_mprog_pos_before; bpf_mprog_pos_exact |
| loading | invalid access to memory, mem_size=552 off=552 size=4 | 3 | _ext4_show_options; ext4_seq_options_show; ext4_show_options |
| loading | invalid access to memory, mem_size=6 off=6 size=1 | 3 | dev_vprintk_emit; l1tf_cmdline; oops_setup |
| loading | invalid access to memory, mem_size=64 off=64 size=8 | 3 | __rht_bucket_nested; nested_bucket_table_free; rht_bucket_nested_insert |
| loading | invalid access to memory, mem_size=728 off=728 size=8 | 3 | do_ip_setsockopt; netlink_has_listeners; sk_psock_verdict_data_ready |
| loading | invalid access to memory, mem_size=8 off=152 size=8 | 3 | rtnl_ensure_unique_netns; rtnl_link_get_net_capable; rtnl_link_get_net_ifla |
| loading | invalid access to memory, mem_size=8 off=16 size=8 | 3 | nh_check_attr_group; nh_grp_hw_stats_report_delta; param_array_free |
| loading | invalid access to memory, mem_size=8 off=8 size=1 | 3 | acpi_cmos_rtc_space_handler; acpi_ex_field_datum_io; acpi_parse_x2apic_nmi |
| loading | invalid access to memory, mem_size=8 off=8 size=4 | 3 | acpi_parse_ioapic; acpi_parse_sapic; groups_search |
| loading | invalid access to memory, mem_size=80 off=80 size=8 | 3 | bpf_netns_link_fill_info; tcx_link_fdinfo; tcx_link_fill_info |
| loading | invalid access to memory, mem_size=9216 off=9216 size=4 | 3 | clear_IO_APIC; enable_IO_APIC; setup_IO_APIC_irqs |
| loading | invalid access to memory, mem_size=9216 off=9224 size=8 | 3 | mask_ioapic_entries; restore_ioapic_entries; save_ioapic_entries |
| loading | invalid func unknown#3216 | 3 | change_protection; handle_mm_fault; setup_arg_pages |
| loading | invalid read from stack R7 off=0 size=2 | 3 | __arg_track_join; arg_merge_offsets; fill_from_stack |
| loading | math between percpu_mem pointer and register with unbounded min value is not allowed | 3 | fib_nh_common_init; fib_nh_common_release; rt_fibinfo_free_cpus |
| loading | misaligned access off (0x0; 0xfffffffffffffffc)+0 size 8 | 3 | __x64_sys_getdents; __x64_sys_getdents64; __x64_sys_old_readdir |
| loading | program must be sleepable to call sleepable kfunc css_rstat_flush | 3 | __mem_cgroup_flush_stats; cgroup_base_stat_cputime_show; css_rstat_exit |
| loading | program must be sleepable to call sleepable kfunc strnlen_user | 3 | copy_strings; strndup_user; strnlen_user_nofault |
| loading | recursive call from __btf_scalar_region() to __btf_scalar_region() | 3 | __btf_scalar_region; btf_core_scalar_global; btf_type_is_scalar_region |
| loading | recursive call from __skb_datagram_iter() to __skb_datagram_iter() | 3 | __skb_datagram_iter; skb_copy_and_csum_datagram_msg; skb_copy_datagram_iter |
| loading | recursive call from free_ext_idx() to free_ext_idx() | 3 | ext4_ext_migrate; free_ext_block; free_ext_idx |
| loading | same insn cannot be used with different pointers (ptr_ vs untrusted_ptr_) | 3 | acpi_ds_load1_begin_op; acpi_install_notify_handler; blk_mq_alloc_request |
| loading | same insn cannot be used with different pointers (ptr_or_null_ vs fp) | 3 | register_pernet_operations; unix_gc; unregister_pernet_operations |
| loading | same insn cannot be used with different pointers (rcu_ptr_ vs ptr_) | 3 | __xas_nomem; xas_destroy; xas_nomem |
| loading | same insn cannot be used with different pointers (rdonly_trusted_ptr_ vs untrusted_ptr_) | 3 | __unregister_chrdev_region; acpi_ut_remove_address_range; acpi_ut_remove_interface |
| loading | sleepable global function bpf_test_init() called in non-sleepable prog | 3 | bpf_prog_test_run_flow_dissector; bpf_prog_test_run_nf; bpf_prog_test_run_xdp |
| loading | sleepable global function do_fchmodat() called in non-sleepable prog | 3 | __x64_sys_chmod; __x64_sys_fchmodat; __x64_sys_fchmodat2 |
| loading | sleepable global function path_getxattrat() called in non-sleepable prog | 3 | __x64_sys_fgetxattr; __x64_sys_getxattr; __x64_sys_lgetxattr |
| loading | sleepable global function path_setxattrat() called in non-sleepable prog | 3 | __x64_sys_fsetxattr; __x64_sys_lsetxattr; __x64_sys_setxattr |
| loading | value -137438953472 makes trusted_ptr_ pointer be out of bounds | 3 | ___free_pages; pci_bus_clip_resource; pci_do_resource_release_and_resize |
| loading | value -17179869184 makes trusted_ptr_or_null_ pointer be out of bounds | 3 | cgroup_get_e_css; drain_stock; remove_xps_queue |
| loading | value -2302102470656 makes trusted_ptr_ pointer be out of bounds | 3 | bpf_check_cfg; call_instance; init_func_state |
| loading | value -2302102470656 makes trusted_ptr_or_null_ pointer be out of bounds | 3 | bpf_mark_subprog_exc_cb; btf_prepare_func_args; sort_subprogs_topo |
| loading | value -34359738368 makes ptr_ pointer be out of bounds | 3 | bpf_subprog_is_global; queued_spin_lock_slowpath; unreserve_highatomic_pageblock |
| loading | value -360777252864 makes ptr_ pointer be out of bounds | 3 | bpf_get_stack_raw_tp; bpf_get_stackid_raw_tp; bpf_perf_event_output_raw_tp |
| loading | value -68719476736 makes mem pointer be out of bounds | 3 | pcpu_block_refresh_hint; sk_msg_clone; sk_msg_return |
| loading | R0 invalid mem access 'trusted_ptr_or_null_' | 2 | cgroup_finalize_control; cgroup_lock_and_drain_offline |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 2 | chip_data_update; free_moved_vector |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22000; 0x1fff) | 2 | get_perf_callchain; put_callchain_entry |
| loading | R0 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 2 | dev_hash_map_redirect; inet_lookup_ifaddr_rcu |
| loading | R0 is ptr_task_struct invalid variable offset: off=2020, var_off=(0x0; 0xff) | 2 | perf_swevent_put_recursion_context; perf_trace_run_bpf_submit |
| loading | R0 pointer += pointer prohibited | 2 | inode_bit_waitqueue; vmap_node_shrink_count |
| loading | R1 invalid mem access 'untrusted_btf_func' | 2 | posix_cpu_timer_wait_running; tcp_undo_cwnd_reduction |
| loading | R1 is ptr_bpf_insn_aux_data invalid variable offset: off=87, var_off=(0x0; 0xfffffffff8) | 2 | bpf_compute_scc; bpf_insn_successors |
| loading | R1 is ptr_cacheinfo invalid variable offset: off=4, var_off=(0x0; 0x7ffffffff8) | 2 | cpu_map_shared_cache; update_per_cpu_data_slice_size |
| loading | R1 is ptr_cacheinfo invalid variable offset: off=40, var_off=(0x0; 0x7ffffffff8) | 2 | last_level_cache_is_shared; last_level_cache_is_valid |
| loading | R1 is ptr_callback_head invalid negative access: off=-8 | 2 | __tlb_remove_table_one_rcu; bpf_task_work_callback |
| loading | R1 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 2 | __ip_dev_find; dev_map_hash_lookup_elem |
| loading | R1 is ptr_hlist_node invalid negative access: off=-328 | 2 | blk_mq_hctx_notify_offline; blk_mq_hctx_notify_online |
| loading | R1 is ptr_hlist_node invalid negative access: off=-80 | 2 | page_pool_check_memory_provider; show_cons_active |
| loading | R1 is ptr_inode invalid negative access: off=-142 | 2 | ext4_fill_raw_inode; ext4_symlink |
| loading | R1 is ptr_inode invalid negative access: off=-16 | 2 | ovl_dir_modified; shmem_undo_range |
| loading | R1 is ptr_inode invalid negative access: off=-168 | 2 | ext4_destroy_inline_data_nolock; ext4_evict_inode |
| loading | R1 is ptr_inode invalid negative access: off=-8 | 2 | ovl_instantiate; ovl_set_upperdata |
| loading | R1 is ptr_irq_domain invalid variable offset: off=176, var_off=(0x0; 0x7fffffff8) | 2 | irq_domain_pop_irq; irq_domain_push_irq |
| loading | R1 is ptr_list_head invalid negative access: off=-48 | 2 | audit_tag_tree; audit_trim_trees |
| loading | R1 is ptr_list_head invalid negative access: off=-7 | 2 | reclaim_clean_pages_from_list; reclaim_pages |
| loading | R1 is ptr_pglist_data invalid variable offset: off=96, var_off=(0x0; 0xfc0) | 2 | dec_zone_page_state; inc_zone_page_state |
| loading | R1 is ptr_task_struct invalid variable offset: off=2378, var_off=(0x0; 0x7fff8) | 2 | x86_fsbase_read_task; x86_gsbase_read_task |
| loading | R1 must be a known constant | 2 | bpf_obj_new_impl; bpf_percpu_obj_new_impl |
| loading | R12 max value is outside of the allowed memory range | 2 | acpi_ps_get_arg; uuid_string |
| loading | R12 pointer arithmetic with >>= operator prohibited | 2 | __d_lookup_unhash; lookup_nulls_elem_raw |
| loading | R2 !read_ok | 2 | hash_cands; posixtimer_get_target |
| loading | R2 is ptr_ext4_ext_path invalid variable offset: off=32, var_off=(0x0; 0x3ffff0) | 2 | ext4_ext_try_to_merge; ext4_ext_try_to_merge_right |
| loading | R2 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | dev_add_physical_location; ged_probe |
| loading | R2 is ptr_hlist_node invalid negative access: off=-40 | 2 | __pr_flush; console_unblank |
| loading | R2 is ptr_list_head invalid negative access: off=-8 | 2 | dev_cpu_dead; trace_kprobe_error_injectable |
| loading | R2 is ptr_nlattr invalid variable offset: off=-1, var_off=(0x0; 0xffff) | 2 | fib_metrics_match; ip_fib_metrics_init |
| loading | R2 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 2 | page_pool_alloc_netmems; page_pool_update_nid |
| loading | R3 invalid mem access 'untrusted_btf_func' | 2 | tcp_try_keep_open; tcp_try_to_open |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | sched_balance_rq; smp_call_function_many_cond |
| loading | R3 is ptr_bpf_array invalid variable offset: off=304, var_off=(0x0; 0x7fffffff8) | 2 | percpu_array_map_lookup_elem; percpu_array_map_seq_show_elem |
| loading | R3 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 2 | bpf_add_kfunc_desc; check_subprogs |
| loading | R3 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 2 | irq_percpu_disable; irq_percpu_enable |
| loading | R3 is ptr_dma_block invalid variable offset: off=0, var_off=(0x0; 0xfffffff8) | 2 | dma_pool_alloc; dma_pool_free |
| loading | R3 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 2 | filemap_get_folios_dirty; find_lock_entries |
| loading | R3 is ptr_request_queue invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | blk_queue_flag_clear; blk_queue_flag_set |
| loading | R3 is ptr_xa_node invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 2 | xas_clear_mark; xas_set_mark |
| loading | R3 pointer \|= pointer prohibited | 2 | __perf_event_task_sched_out; print_unknown_bootoptions |
| loading | R4 !read_ok | 2 | ext4_xattr_value_same; verify_reserved_gdb |
| loading | R4 32-bit pointer arithmetic prohibited | 2 | ext4_mb_scan_aligned; hash_bucket |
| loading | R4 is ptr_bpf_func_info invalid variable offset: off=4, var_off=(0x0; 0x7fffffff8) | 2 | bpf_prog_kallsyms_add; native_result_buffer_state |
| loading | R4 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 2 | filemap_get_folios_tag; find_get_entries |
| loading | R4 is ptr_inode invalid negative access: off=-656 | 2 | balance_dirty_pages_ratelimited_flags; force_page_cache_ra |
| loading | R4 is ptr_list_head invalid negative access: off=-24 | 2 | change_gro_flush_timeout; netdev_sw_irq_coalesce_default_on |
| loading | R4 is ptr_list_head invalid negative access: off=-8 | 2 | __locks_insert_block; change_napi_defer_hard_irqs |
| loading | R4 is ptr_x86_topology_system invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 2 | topology_get_logical_id; topology_unit_count |
| loading | R5 bitwise operator &= on pointer prohibited | 2 | arch_invalidate_pmem; clflush_cache_range |
| loading | R5 bitwise operator \|= on pointer prohibited | 2 | insert_work; rwsem_mark_wake |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 2 | bpf_fetch_kfunc_arg_meta; bpf_get_kfunc_addr |
| loading | R5 is ptr_xa_node invalid variable offset: off=48, var_off=(0x0; 0x1f8) | 2 | xas_next_entry.31045; xas_next_entry.31066 |
| loading | R6 invalid mem access 'btf_func' | 2 | ext4_destroy_system_zone; release_system_zone |
| loading | R6 invalid mem access 'untrusted_btf_func' | 2 | tcp_rcv_fastopen_synack; tcp_sacktag_walk |
| loading | R6 is ptr_bpf_map invalid variable offset: off=288, var_off=(0x0; 0x7fffffff8) | 2 | bpf_fd_reuseport_array_update_elem; reuseport_array_delete_elem |
| loading | R6 is ptr_device invalid negative access: off=-8 | 2 | acpi_device_probe; acpi_device_remove |
| loading | R6 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | pnpacpi_disable_resources; pnpacpi_set_resources |
| loading | R6 is ptr_hlist_node invalid negative access: off=-24 | 2 | inet_bhash2_addr_any_conflict; raw_icmp_error |
| loading | R6 is ptr_hlist_node invalid negative access: off=-56 | 2 | bpf_trampoline_update; bpf_trampoline_update_link |
| loading | R6 is ptr_list_head invalid negative access: off=-8 | 2 | netns_bpf_pernet_pre_exit; tcp_set_congestion_control |
| loading | R6 is ptr_sched_dl_entity invalid negative access: off=-392 | 2 | start_dl_timer; task_contending |
| loading | R6 is ptr_work_struct invalid negative access: off=-32 | 2 | async_run_entry_fn; do_ploaddata_rmfs |
| loading | R7 invalid mem access 'untrusted_btf_func' | 2 | tcp_ld_RTO_revert; tcp_newreno_mark_lost |
| loading | R7 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 2 | __cpa_process_fault; populate_extra_pmd |
| loading | R7 is ptr_hlist_node invalid negative access: off=-152 | 2 | d_walk; scan_positives |
| loading | R7 is ptr_inode invalid negative access: off=-56 | 2 | ext4_fc_track_template; proc_map_files_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-64 | 2 | proc_fd_instantiate; proc_fdinfo_instantiate |
| loading | R7 is ptr_list_head invalid negative access: off=-8 | 2 | acpi_device_del_work_fn; kprobe_optimizer_thread |
| loading | R7 is ptr_work_struct invalid negative access: off=-16 | 2 | bio_alloc_rescue; cgroup_pidlist_destroy_work_fn |
| loading | R7 min value is negative, either use unsigned index or do a if (index >=0) check. | 2 | bitmap_parse; unit_free_rcu |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-16 | 2 | software_node_notify; software_node_notify_remove |
| loading | R8 is ptr_fwnode_handle invalid negative access: off=-8 | 2 | acpi_dma_get_range; acpi_pci_bridge_d3 |
| loading | R8 is ptr_list_head invalid negative access: off=-40 | 2 | blk_mq_dispatch_rq_list; netdev_nl_sock_priv_destroy |
| loading | R9 invalid mem access 'mem_or_null' | 2 | acpi_ex_convert_to_string; ext4_process_orphan |
| loading | R9 invalid mem access 'untrusted_ptr_or_null_' | 2 | __follow_mount_rcu; vmalloc_dump_obj |
| loading | R9 is ptr_list_head invalid negative access: off=-64 | 2 | clocksource_watchdog; lock_mnt_tree |
| loading | R9 is ptr_list_head invalid negative access: off=-8 | 2 | check_all_holdout_tasks; process_scheduled_works |
| loading | access beyond struct bpf_map at off 368 size 4 | 2 | sock_hash_free; sock_map_remove_links |
| loading | access beyond struct fwnode_handle at off 1096 size 8 | 2 | acpi_bind_one; acpi_unbind_one |
| loading | access beyond struct kobject at off 64 size 8 | 2 | elv_attr_show; elv_attr_store |
| loading | access beyond struct list_head at off 16 size 4 | 2 | klist_next; klist_prev |
| loading | access beyond struct list_head at off 64 size 4 | 2 | drop_pagecache_sb; sync_bdevs |
| loading | access beyond struct list_head at off 840 size 4 | 2 | dev_getfirstbyhwtype; netdev_get_by_flags_rcu |
| loading | access beyond struct page at off 112 size 4 | 2 | folio_add_file_rmap_ptes; folio_remove_rmap_ptes |
| loading | access beyond struct raw_spinlock at off 0 size 8 | 2 | perf_event_exec; perf_event_exit_task_context |
| loading | access beyond struct sigqueue at off 80 size 4 | 2 | __sigqueue_free; posixtimer_deliver_signal |
| loading | access beyond struct tty_port at off 364 size 4 | 2 | uart_dtr_rts; uart_free_xmit_buf |
| loading | arg#0 has pointer tag, but is not a pointer type | 2 | release_pages; rtc_tm_to_ktime |
| loading | arg#0 pointer type STRUCT fpstate must point to scalar, or struct with scalar | 2 | fpregs_lock_and_load; switch_fpu_return |
| loading | arg#1 has pointer tag, but is not a pointer type | 2 | ethtool_check_max_channel; zero_fill_bio_iter |
| loading | arg#1 pointer type STRUCT msi_msg must point to scalar, or struct with scalar | 2 | ioapic_configure_entry; msi_domain_set_affinity |
| loading | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | 2 | __d_add; d_add |
| loading | cannot access ptr member module with moff 0 in struct (anon) with off 0 size 4 | 2 | trace_event_dyn_put_ref; trace_event_dyn_try_get_ref |
| loading | cannot access ptr member next with moff 0 in struct (anon) with off 0 size 4 | 2 | kauditd_send_queue; kobject_uevent_net_broadcast |
| loading | cannot return stack pointer to the caller | 2 | range_string; resource_string |
| loading | dereference of modified mem_or_null ptr R1 off=1 disallowed | 2 | bpf_strchrnul; bpf_strrchr |
| loading | invalid access to memory, mem_size=1 off=11 size=4 | 2 | percpu_area_store16_emit; percpu_store16_emit |
| loading | invalid access to memory, mem_size=1 off=12 size=4 | 2 | percpu_area_store32_emit; percpu_store32_emit |
| loading | invalid access to memory, mem_size=1 off=15 size=4 | 2 | percpu_area_store64_emit; percpu_store64_emit |
| loading | invalid access to memory, mem_size=1 off=3 size=4 | 2 | ebpfos_kop_percpu_area_read32_emit_x86; ebpfos_kop_percpu_read32_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=9 size=4 | 2 | percpu_area_store8_emit; percpu_store8_emit |
| loading | invalid access to memory, mem_size=10 off=10 size=1 | 2 | acpi_ex_convert_to_object_type_string; acpi_ex_do_concatenate |
| loading | invalid access to memory, mem_size=10 off=10 size=2 | 2 | arg_track_eq; verbose_arg_track |
| loading | invalid access to memory, mem_size=136 off=152 size=1 | 2 | ipv4_confirm_neigh; ipv4_neigh_lookup |
| loading | invalid access to memory, mem_size=16 off=16 size=4 | 2 | __sock_cmsg_send; rb_validate_buffer |
| loading | invalid access to memory, mem_size=16 off=24 size=8 | 2 | match_token; tag_mounts |
| loading | invalid access to memory, mem_size=20 off=20 size=1 | 2 | ip_mc_msfilter; tcp_parse_mss_option |
| loading | invalid access to memory, mem_size=20 off=20 size=4 | 2 | tcp_gro_receive; tcp_validate_incoming |
| loading | invalid access to memory, mem_size=200 off=208 size=8 | 2 | inet_csk_route_child_sock; inet_csk_route_req |
| loading | invalid access to memory, mem_size=2096 off=2096 size=8 | 2 | pfn_range_is_mapped; reserve_initrd |
| loading | invalid access to memory, mem_size=2624 off=2640 size=4 | 2 | __e820__range_update; _e820__mapped_any |
| loading | invalid access to memory, mem_size=328 off=328 size=4 | 2 | arp_solicit; perf_trace_neigh_update |
| loading | invalid access to memory, mem_size=40 off=40 size=1 | 2 | linked_regs_pack; xdpf_clone |
| loading | invalid access to memory, mem_size=40 off=40 size=8 | 2 | iov_iter_alignment_iovec; iov_npages |
| loading | invalid access to memory, mem_size=48 off=48 size=8 | 2 | __reuseport_detach_sock; reuseport_detach_sock |
| loading | invalid access to memory, mem_size=536 off=-104 size=8 | 2 | shmem_inode_acct_blocks; shmem_inode_unacct_blocks |
| loading | invalid access to memory, mem_size=536 off=-160 size=8 | 2 | ext4_inode_is_fast_symlink; ext4_xattr_get |
| loading | invalid access to memory, mem_size=536 off=-32 size=8 | 2 | __ext4_ext_dirty; ext4_swap_extents |
| loading | invalid access to memory, mem_size=536 off=-40 size=8 | 2 | ext4_update_inode_size; ext4_zero_range |
| loading | invalid access to memory, mem_size=536 off=-72 size=8 | 2 | proc_fd_permission; proc_pid_permission |
| loading | invalid access to memory, mem_size=536 off=696 size=2 | 2 | ext4_get_max_inline_size; get_max_inline_xattr_value_size |
| loading | invalid access to memory, mem_size=536 off=698 size=2 | 2 | ext4_read_inline_link; ext4_write_inline_data |
| loading | invalid access to memory, mem_size=536 off=856 size=8 | 2 | ext4_xattr_block_csum; ext4_xattr_block_csum_set |
| loading | invalid access to memory, mem_size=64 off=216 size=8 | 2 | virtqueue_map_page_attrs; virtqueue_unmap_page_attrs |
| loading | invalid access to memory, mem_size=64 off=248 size=8 | 2 | blk_mq_alloc_request_hctx; call_rcu_tasks |
| loading | invalid access to memory, mem_size=64 off=72 size=8 | 2 | pcpu_setup_first_chunk; setup_pebs_adaptive_sample_data |
| loading | invalid access to memory, mem_size=7 off=7 size=1 | 2 | pnpacpi_parse_irq_option; process_sysctl_arg |
| loading | invalid access to memory, mem_size=728 off=1116 size=4 | 2 | tcp_delack_max; udp_lib_setsockopt |
| loading | invalid access to memory, mem_size=728 off=1144 size=8 | 2 | tcp_mtu_to_mss; tcp_setsockopt |
| loading | invalid access to memory, mem_size=728 off=1512 size=4 | 2 | sock_set_timestamping; tcp_stream_memory_free |
| loading | invalid access to memory, mem_size=728 off=1600 size=4 | 2 | tcp_data_ready; tcp_send_ack |
| loading | invalid access to memory, mem_size=728 off=736 size=4 | 2 | netlink_unicast; tcp_get_metrics |
| loading | invalid access to memory, mem_size=728 off=740 size=2 | 2 | do_ip_getsockopt; ip_build_and_send_pkt |
| loading | invalid access to memory, mem_size=728 off=784 size=8 | 2 | ip_mc_gsfget; ip_mc_msfget |
| loading | invalid access to memory, mem_size=8 off=120 size=8 | 2 | ip_tunnel_netlink_encap_parms; ndo_dflt_fdb_add |
| loading | invalid access to memory, mem_size=80 off=96 size=8 | 2 | audit_tree_match; bpf_tracing_link_fill_link_info |
| loading | invalid access to memory, mem_size=9216 off=9233 size=1 | 2 | IO_APIC_get_PCI_irq_vector; find_isa_irq_apic |
| loading | invalid func unknown#1592 | 2 | ethtool_get_features; handle_futex_death |
| loading | invalid func unknown#2216 | 2 | ethtool_get_settings; ptrace_readdata |
| loading | invalid func unknown#3120 | 2 | bpf_copy_to_user; bpf_iter_link_fill_link_info |
| loading | invalid func unknown#456 | 2 | alloc_bulk; bpf_mem_alloc_init |
| loading | invalid func unknown#472 | 2 | current_objcg_update; sock_map_link_update_prog |
| loading | invalid read from stack R1 off=0 size=8 | 2 | __filemap_fdatawait_range; filemap_splice_read |
| loading | invalid read from stack R2 off=30 size=2 | 2 | intel_pmu_drain_arch_pebs; intel_pmu_drain_pebs_icl |
| loading | invalid read from stack R3 off=0 size=1 | 2 | record_print_text; sk_getsockopt |
| loading | invalid read from stack R4 off=0 size=1 | 2 | proc_put_long; x86_pmu_commit_txn |
| loading | invalid read from stack R5 off=0 size=1 | 2 | arp_constructor; x86_pmu_add |
| loading | invalid read from stack R6 off=0 size=1 | 2 | console_setup; perf_event_text_poke_output |
| loading | invalid write to stack R3 off=0 size=8 | 2 | __netdev_walk_all_lower_dev; __netdev_walk_all_upper_dev |
| loading | kernel function save_fpregs_to_fpstate args#0 expected pointer to STRUCT fpu but R1 has a pointer to STRUCT task_struct | 2 | __switch_to; kernel_fpu_begin_mask |
| loading | math between ptr_ pointer and register with unbounded min value is not allowed | 2 | __alloc_frozen_pages_noprof; do_shrink_slab |
| loading | math between ptr_or_null_ pointer and 8224014511697361600 is not allowed | 2 | jbd2_journal_clear_features; jbd2_mark_journal_empty |
| loading | math between ptr_or_null_ pointer and 8522825728 is not allowed | 2 | intel_pmu_lbr_read_32; intel_pmu_lbr_read_64 |
| loading | math between rdonly_mem pointer and 8224014511697361600 is not allowed | 2 | block_invalidate_folio; jbd2_journal_invalidate_folio |
| loading | mem_or_null pointer offset -9223372036854775808 is not allowed | 2 | get_kthread_comm; seccomp_names_from_actions_logged |
| loading | misaligned access off 0+39 size 4 | 2 | folio_get_anon_vma; folio_lock_anon_vma_read |
| loading | recursive call from __btf_same_scalar_layout() to __btf_same_scalar_layout() | 2 | __btf_same_scalar_layout; btf_same_scalar_layout |
| loading | recursive call from __skb_splice_bits() to __skb_splice_bits() | 2 | __skb_splice_bits; skb_splice_bits |
| loading | recursive call from bpf_core_match_member() to bpf_core_match_member() | 2 | bpf_core_calc_relo_insn; bpf_core_match_member |
| loading | recursive call from btf_field_ranges() to btf_field_ranges() | 2 | btf_field_ranges; check_btf_field_ranges |
| loading | recursive call from cell_layout() to cell_layout() | 2 | cell_layout; process_kf_arg_ptr_to_btf_id |
| loading | recursive call from eventfs_set_attrs() to eventfs_set_attrs() | 2 | eventfs_remount; eventfs_set_attrs |
| loading | recursive call from operations_fields() to operations_fields() | 2 | operations_alloc; operations_fields |
| loading | recursive call from parse_probe_arg() to parse_probe_arg() | 2 | parse_probe_arg; traceprobe_parse_probe_arg |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs fp) | 2 | __blk_mq_sched_dispatch_requests; dattrs_equal |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs untrusted_ptr_or_null_) | 2 | acpi_wakeup_cpu; posix_cpu_timer_del |
| loading | same insn cannot be used with different pointers (untrusted_ptr_or_null_ vs trusted_ptr_) | 2 | acpi_pci_root_create; audit_update_lsm_rules |
| loading | sleepable global function __copy_siginfo_from_user() called in non-sleepable prog | 2 | __x64_sys_rt_sigqueueinfo; __x64_sys_rt_tgsigqueueinfo |
| loading | sleepable global function __get_old_timespec32() called in non-sleepable prog | 2 | get_old_itimerspec32; get_old_timespec32 |
| loading | sleepable global function aa_simple_write_to_buffer() called in non-sleepable prog | 2 | policy_update; profile_remove |
| loading | sleepable global function bpf_raw_tp_link_attach() called in non-sleepable prog | 2 | bpf_raw_tracepoint_open; link_create |
| loading | sleepable global function copy_mnt_id_req() called in non-sleepable prog | 2 | __x64_sys_listmount; __x64_sys_statmount |
| loading | sleepable global function copy_msghdr_from_user() called in non-sleepable prog | 2 | ___sys_recvmsg; ___sys_sendmsg |
| loading | sleepable global function copy_uabi_to_xstate() called in non-sleepable prog | 2 | copy_sigframe_from_user_to_xstate; copy_uabi_from_kernel_to_xstate |
| loading | sleepable global function do_futimesat() called in non-sleepable prog | 2 | __x64_sys_futimesat; __x64_sys_utimes |
| loading | sleepable global function do_readlinkat() called in non-sleepable prog | 2 | __x64_sys_readlink; __x64_sys_readlinkat |
| loading | sleepable global function do_sched_setscheduler() called in non-sleepable prog | 2 | __x64_sys_sched_setparam; __x64_sys_sched_setscheduler |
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
| loading | value -1152921504606846976 makes trusted_ptr_or_null_ pointer be out of bounds | 2 | ovl_dentry_clear_flag; ovl_dentry_set_flag |
| loading | value -12884901888 makes ptr_or_null_ pointer be out of bounds | 2 | perform_atomic_semop; perform_atomic_semop_slow |
| loading | value -17179869184 makes mem_or_null pointer be out of bounds | 2 | gup_fast_pud_leaf; kmem_cache_free_bulk |
| loading | value -17179869184 makes rcu_ptr_or_null_ pointer be out of bounds | 2 | bpf_get_mem_cgroup; online_css |
| loading | value -206158430208 makes ptr_or_null_ pointer be out of bounds | 2 | blk_mq_alloc_tag_set; init_srcu_struct_nodes |
| loading | value -4294967295 makes ptr_ pointer be out of bounds | 2 | rb_get_reader_page; rb_update_meta_page |
| loading | value -558345748480 makes ptr_ pointer be out of bounds | 2 | intel_start_scheduling; intel_stop_scheduling |
| loading | value -8589934592 makes rdonly_mem pointer be out of bounds | 2 | ext4_fc_mark_ineligible; neigh_proc_update |
| loading | value -85899345920 makes ptr_or_null_ pointer be out of bounds | 2 | dyn_constraint; ovl_layer_set_xwhiteouts |
| loading | Global function bpf_trace_run12() with 13 > 5 args. Buggy compiler. | 1 | bpf_trace_run12 |
| loading | Global function format_decode() return value not void or scalar. Only those are supported. | 1 | format_decode |
| loading | Global function next_tgid() return value not void or scalar. Only those are supported. | 1 | next_tgid |
| loading | Global function rtnl_fill_ifinfo() with 13 > 5 args. Buggy compiler. | 1 | rtnl_fill_ifinfo |
| loading | R0 invalid mem access 'rdonly_mem_or_null' | 1 | copy_view_bytes |
| loading | R0 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | ovl_lookup_layer |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpus_share_smt |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22000; 0x1ff8) | 1 | folio_mark_accessed |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=20482, var_off=(0x0; 0x78) | 1 | perf_arch_instruction_pointer |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | ebpfos_ptview_irq_exit |
| loading | R0 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0xff) | 1 | acpi_get_ioapic_id |
| loading | R0 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_obj_stack_push |
| loading | R0 is ptr_bio invalid negative access: off=-24 | 1 | iomap_add_to_ioend |
| loading | R0 is ptr_bio_vec invalid variable offset: off=12, var_off=(0x0; 0xffff0) | 1 | __bio_add_page |
| loading | R0 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | blk_dump_rq_flags |
| loading | R0 is ptr_bpf_insn_aux_data invalid variable offset: off=80, var_off=(0x0; 0xfffffffff8) | 1 | sanitize_ptr_alu |
| loading | R0 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move |
| loading | R0 is ptr_btf_id_set8 invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | btf_kfunc_id_set_contains |
| loading | R0 is ptr_btf_struct_metas invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | btf_find_struct_meta |
| loading | R0 is ptr_cpudl_item invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | cpudl_heapify |
| loading | R0 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffffffc0) | 1 | get_next_modinfo |
| loading | R0 is ptr_elf64_shdr invalid variable offset: off=8, var_off=(0x0; 0x3fffc0) | 1 | apply_relocations |
| loading | R0 is ptr_hlist_node invalid negative access: off=-16 | 1 | sock_hash_lookup_elem_raw |
| loading | R0 is ptr_inode invalid negative access: off=-96 | 1 | ext4_orphan_cleanup |
| loading | R0 is ptr_list_head invalid negative access: off=-8 | 1 | __sk_msg_recvmsg |
| loading | R0 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | bio_check_pages_dirty |
| loading | R0 is ptr_list_head invalid variable offset: off=32, var_off=(0x0; 0x1ffffffffffffff8) | 1 | pnp_possible_config |
| loading | R0 is ptr_map_range invalid variable offset: off=23, var_off=(0x0; 0xffffffff8) | 1 | split_mem_range |
| loading | R0 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_bind_sb_channel_queue |
| loading | R0 is ptr_pipe_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff8) | 1 | splice_to_pipe |
| loading | R0 is ptr_rb_node invalid negative access: off=-32 | 1 | anon_vma_interval_tree_insert |
| loading | R0 is ptr_rb_node invalid negative access: off=-56 | 1 | vma_interval_tree_insert |
| loading | R0 is ptr_task_struct invalid variable offset: off=2020, var_off=(0x0; 0x7fffffff) | 1 | __perf_sw_event |
| loading | R0 is ptr_topo_scan invalid variable offset: off=36, var_off=(0x0; 0x3fffffffc) | 1 | topology_set_dom |
| loading | R0 max value is outside of the allowed memory range | 1 | acpi_ds_init_object_from_op |
| loading | R0 min value is negative, either use unsigned index or do a if (index >=0) check. | 1 | do_split |
| loading | R0 pointer arithmetic on btf_func_or_null prohibited | 1 | bpf_jit_binary_pack_hdr |
| loading | R0 pointer \|= pointer prohibited | 1 | topa_alloc |
| loading | R1 cannot write into rdonly_untrusted_mem | 1 | d_same_name |
| loading | R1 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | skb_checksum_setup |
| loading | R1 invalid mem access 'trusted_btf_func_or_null' | 1 | __block_write_begin_int |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x17000; 0x7f8) | 1 | run_timer_softirq |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | napi_skb_cache_put |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=40, var_off=(0x24c40; 0x318) | 1 | workqueue_softirq_action |
| loading | R1 is ptr_aa_perms invalid variable offset: off=0, var_off=(0x0; 0x3ffffffffc) | 1 | aa_do_perms |
| loading | R1 is ptr_acpi_resource invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | acpi_rs_get_aml_length |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_install_table_with_override |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=20, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_load_namespace |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=26, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_is_table_loaded |
| loading | R1 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0xff) | 1 | map_madt_entry |
| loading | R1 is ptr_acpi_walk_state invalid variable offset: off=864, var_off=(0x0; 0x7f8) | 1 | acpi_ds_eval_data_object_operands |
| loading | R1 is ptr_bio invalid negative access: off=-24 | 1 | iomap_split_ioend |
| loading | R1 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | bio_truncate |
| loading | R1 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_find_and_get_req |
| loading | R1 is ptr_bpf_insn_aux_data invalid variable offset: off=0, var_off=(0x0; 0xfffffffff8) | 1 | save_aux_ptr_type |
| loading | R1 is ptr_bpf_insn_aux_data invalid variable offset: off=60, var_off=(0x0; 0xfffffffff8) | 1 | clear_caller_saved_regs |
| loading | R1 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move_to_free |
| loading | R1 is ptr_bpf_map invalid variable offset: off=0, var_off=(0x0; 0x3fffffff) | 1 | bpf_struct_ops_map_update_elem |
| loading | R1 is ptr_bpf_map invalid variable offset: off=304, var_off=(0x0; 0xffffffff0) | 1 | insn_array_update_elem |
| loading | R1 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x7; 0x1ffffffff8) | 1 | bpf_remove_insns |
| loading | R1 is ptr_bpf_prog_aux invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 1 | bpf_prog_stream_read |
| loading | R1 is ptr_bpf_reg_state invalid variable offset: off=92, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_graph_node |
| loading | R1 is ptr_bpf_stack_map invalid variable offset: off=312, var_off=(0x0; 0x7fffffff8) | 1 | bpf_stackmap_extract |
| loading | R1 is ptr_bpf_trampoline invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | bpf_trampoline_link_prog |
| loading | R1 is ptr_bpf_verifier_env invalid variable offset: off=3256, var_off=(0x0; 0x7fffffffff0) | 1 | bpf_optimize_bpf_loop |
| loading | R1 is ptr_buffer_data_page invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | rb_move_tail |
| loading | R1 is ptr_callback_head invalid negative access: off=-296 | 1 | perf_pending_task |
| loading | R1 is ptr_callback_head invalid negative access: off=-4 | 1 | neigh_rcu_free_parms |
| loading | R1 is ptr_cgroup invalid variable offset: off=776, var_off=(0x0; 0x3fffffff8) | 1 | bpf_cgroup_ancestor |
| loading | R1 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | multi_cpu_stop |
| loading | R1 is ptr_device invalid negative access: off=-4 | 1 | cpu_is_hotpluggable |
| loading | R1 is ptr_device invalid negative access: off=-492 | 1 | acpi_init_properties |
| loading | R1 is ptr_elevator_queue invalid variable offset: off=0, var_off=(0x0; 0x3f8) | 1 | elv_rqhash_add |
| loading | R1 is ptr_elf64_shdr invalid variable offset: off=16, var_off=(0x0; 0x3fffffffc0) | 1 | module_section_image_symbol |
| loading | R1 is ptr_ext4_ext_path invalid variable offset: off=32, var_off=(0x0; 0x3ffff0) | 1 | ext4_ext_correct_indexes |
| loading | R1 is ptr_ext4_new_group_data invalid variable offset: off=8, var_off=(0x0; 0x3ffffffff0) | 1 | set_flexbg_block_bitmap |
| loading | R1 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_free_space |
| loading | R1 is ptr_fiemap_extent invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff8) | 1 | fiemap_fill_next_extent |
| loading | R1 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 1 | iomap_write_begin |
| loading | R1 is ptr_fsmap_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffffc0) | 1 | ext4_getfsmap_format |
| loading | R1 is ptr_hlist_node invalid negative access: off=-152 | 1 | __dentry_kill |
| loading | R1 is ptr_hlist_node invalid negative access: off=-24 | 1 | inet_bind2_bucket_find |
| loading | R1 is ptr_hlist_node invalid negative access: off=-32 | 1 | fsnotify_update_sb_watchers |
| loading | R1 is ptr_hlist_nulls_node invalid variable offset: off=48, var_off=(0x0; 0xfffffff8) | 1 | htab_of_map_free |
| loading | R1 is ptr_hrtimer invalid negative access: off=-1808 | 1 | tcp_pace_kick |
| loading | R1 is ptr_icmpmsg_mib invalid variable offset: off=0, var_off=(0x800; 0x7f8) | 1 | icmp_out_count |
| loading | R1 is ptr_inet_ehash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __inet_lookup_established |
| loading | R1 is ptr_inode invalid negative access: off=-148 | 1 | __ext4_find_entry |
| loading | R1 is ptr_inode invalid negative access: off=-32 | 1 | ovl_set_dir_cache |
| loading | R1 is ptr_inode invalid negative access: off=-40 | 1 | ext4_alloc_file_blocks |
| loading | R1 is ptr_inode invalid negative access: off=-656 | 1 | __folio_mark_dirty |
| loading | R1 is ptr_irq_work invalid negative access: off=-120 | 1 | rto_push_irq_work_func |
| loading | R1 is ptr_irq_work invalid negative access: off=-16 | 1 | bpf_mem_refill |
| loading | R1 is ptr_irq_work invalid negative access: off=-24 | 1 | bpf_task_work_irq |
| loading | R1 is ptr_irq_work invalid negative access: off=-8 | 1 | free_deferred_objects |
| loading | R1 is ptr_kiocb invalid negative access: off=-8 | 1 | lo_rw_aio_complete |
| loading | R1 is ptr_kioctx_table invalid variable offset: off=24, var_off=(0x0; 0x7fffffff8) | 1 | lookup_ioctx |
| loading | R1 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_lookup |
| loading | R1 is ptr_list_head invalid negative access: off=-16 | 1 | fwnode_links_purge_suppliers |
| loading | R1 is ptr_list_head invalid negative access: off=-160 | 1 | cgroup_migrate_execute |
| loading | R1 is ptr_list_head invalid negative access: off=-184 | 1 | tty_lookup_driver |
| loading | R1 is ptr_list_head invalid negative access: off=-1904 | 1 | css_task_iter_next |
| loading | R1 is ptr_list_head invalid negative access: off=-216 | 1 | __dev_close_many |
| loading | R1 is ptr_list_head invalid negative access: off=-36 | 1 | bpf_iter_kmem_cache_next |
| loading | R1 is ptr_list_head invalid negative access: off=-64 | 1 | clocksource_select_watchdog |
| loading | R1 is ptr_list_head invalid variable offset: off=48, var_off=(0x0; 0x1ffffffffffffffc) | 1 | __audit_filter_op |
| loading | R1 is ptr_llist_node invalid negative access: off=-8 | 1 | rcu_sr_normal_gp_cleanup_work |
| loading | R1 is ptr_mem_cgroup invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | __memcg_memory_event |
| loading | R1 is ptr_memcg_vmstats invalid variable offset: off=408, var_off=(0x0; 0x7f8) | 1 | memcg_events |
| loading | R1 is ptr_module_param_attrs invalid variable offset: off=112, var_off=(0x0; 0x3fffffffc0) | 1 | add_sysfs_param |
| loading | R1 is ptr_msi_device_data invalid variable offset: off=48, var_off=(0x0; 0x1ffffffff8) | 1 | msi_remove_device_irq_domain |
| loading | R1 is ptr_netdev_queue invalid variable offset: off=0, var_off=(0x10; 0xffffc0) | 1 | check_sq_full_and_disable |
| loading | R1 is ptr_netdev_queue invalid variable offset: off=136, var_off=(0x0; 0xffffffffc0) | 1 | tx_may_stop |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=144, var_off=(0x0; 0xffffffffc0) | 1 | netif_queue_set_napi |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=160, var_off=(0x0; 0xffffffffc0) | 1 | netif_rxq_has_mp |
| loading | R1 is ptr_netdev_rx_queue invalid variable offset: off=168, var_off=(0x0; 0xffffffffc0) | 1 | netif_rxq_has_unreadable_mp |
| loading | R1 is ptr_nlattr invalid variable offset: off=0, var_off=(0x0; 0x1fffc) | 1 | nla_find |
| loading | R1 is ptr_partial_page invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | buffer_spd_release |
| loading | R1 is ptr_pid invalid variable offset: off=128, var_off=(0x0; 0xffffffff0) | 1 | propagate_has_child_subreaper |
| loading | R1 is ptr_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | x86_pmu_event_init |
| loading | R1 is ptr_rb_node invalid negative access: off=-124 | 1 | proc_readdir_de |
| loading | R1 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_earliest_pushable_dl_task |
| loading | R1 is ptr_receive_queue invalid variable offset: off=752, var_off=(0x0; 0x7ffffc0) | 1 | virtnet_send_rx_ctrl_coal_vq_cmd |
| loading | R1 is ptr_root_domain invalid variable offset: off=176, var_off=(0x0; 0x1ffffff8) | 1 | pull_rt_task |
| loading | R1 is ptr_root_domain invalid variable offset: off=24, var_off=(0x0; 0x1ffffff8) | 1 | sched_cpu_deactivate |
| loading | R1 is ptr_saved invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff0) | 1 | put_link |
| loading | R1 is ptr_send_queue invalid variable offset: off=700, var_off=(0x0; 0x7fffff8) | 1 | virtnet_send_tx_ctrl_coal_vq_cmd |
| loading | R1 is ptr_signal_struct invalid variable offset: off=376, var_off=(0x0; 0x7fffffff8) | 1 | get_task_pid |
| loading | R1 is ptr_sk_msg invalid variable offset: off=32, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_alloc |
| loading | R1 is ptr_smp_text_poke_loc invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | smp_text_poke_int3_handler |
| loading | R1 is ptr_sock invalid variable offset: off=64, var_off=(0x0; 0x1ffffff8) | 1 | sock_enable_timestamp |
| loading | R1 is ptr_sockaddr_unsized invalid variable offset: off=2, var_off=(0x0; 0x7f) | 1 | unix_bind |
| loading | R1 is ptr_spinlock invalid negative access: off=-4 | 1 | __futex_unqueue |
| loading | R1 is ptr_swevent_hlist invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | perf_swevent_add |
| loading | R1 is ptr_timer_base invalid variable offset: off=112, var_off=(0x0; 0x7fffffff8) | 1 | enqueue_timer |
| loading | R1 is ptr_timer_list invalid negative access: off=-296 | 1 | tcp_write_timer |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_consume |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_peek |
| loading | R1 is ptr_trace_buffer_desc invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | ring_buffer_desc |
| loading | R1 is ptr_work_struct invalid negative access: off=-384 | 1 | wb_workfn |
| loading | R1 is ptr_work_struct invalid negative access: off=-56 | 1 | vmpressure_work_fn |
| loading | R1 is ptr_x86_hybrid_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | intel_pmu_filter |
| loading | R1 is ptr_xa_node invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | node_tag_clear |
| loading | R1 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xfffffffffffffff8) | 1 | __radix_tree_delete |
| loading | R1 pointer ^= pointer prohibited | 1 | unix_create1 |
| loading | R1 pointer arithmetic on btf_func_or_null prohibited | 1 | bpf_jit_free |
| loading | R1 pointer arithmetic on trusted_btf_func_or_null prohibited | 1 | do_one_initcall |
| loading | R1 pointer \|= pointer prohibited | 1 | vma_merge_new_range |
| loading | R12 invalid mem access 'untrusted_btf_func_or_null' | 1 | find_entry |
| loading | R12 is ptr_buffer_data_page invalid variable offset: off=16, var_off=(0x0; 0xffffffff) | 1 | rb_buffer_peek |
| loading | R12 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffc0) | 1 | native_kop_rmw_recovery |
| loading | R12 is ptr_hrtimer invalid negative access: off=-288 | 1 | napi_watchdog |
| loading | R12 is ptr_inode invalid negative access: off=-148 | 1 | __ext4_iget |
| loading | R12 is ptr_inode invalid negative access: off=-56 | 1 | ext4_fc_init_inode |
| loading | R12 is ptr_key_vector invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | fib_trie_get_next |
| loading | R12 is ptr_list_head invalid negative access: off=-16 | 1 | count_mounts |
| loading | R12 is ptr_list_head invalid negative access: off=-24 | 1 | decay_va_pool_node |
| loading | R12 is ptr_module invalid variable offset: off=320, var_off=(0x0; 0x7f8) | 1 | move_module |
| loading | R12 is ptr_netdev_queue invalid variable offset: off=144, var_off=(0x0; 0x7fffffffc0) | 1 | virtnet_tx_wake_queue |
| loading | R12 is ptr_netdev_queue invalid variable offset: off=144, var_off=(0x0; 0xffffc0) | 1 | __skb_dequeue_bad_txq |
| loading | R12 is ptr_rb_node invalid negative access: off=-16 | 1 | ns_tree_lookup_rcu |
| loading | R12 is ptr_rb_node invalid negative access: off=-568 | 1 | bpf_ksym_find |
| loading | R12 is ptr_task_struct invalid variable offset: off=808, var_off=(0x0; 0x1ffffff8) | 1 | cpudl_find |
| loading | R2 bitwise operator &= on pointer prohibited | 1 | copy_user_flushcache |
| loading | R2 invalid mem access 'untrusted_btf_func' | 1 | tcp_rcv_synrecv_state_fastopen |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | find_later_rq |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | msi_set_affinity |
| loading | R2 is ptr_acpi_generic_state invalid variable offset: off=16, var_off=(0x0; 0x38) | 1 | acpi_ds_result_push |
| loading | R2 is ptr_acpi_table_desc invalid variable offset: off=20, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_parse_root_table |
| loading | R2 is ptr_acpi_walk_state invalid variable offset: off=872, var_off=(0x0; 0x7f8) | 1 | acpi_ds_call_control_method |
| loading | R2 is ptr_backtrack_state invalid variable offset: off=12, var_off=(0x0; 0x3fc) | 1 | bpf_bt_sync_linked_regs |
| loading | R2 is ptr_bio invalid negative access: off=-24 | 1 | iomap_init_ioend |
| loading | R2 is ptr_bio invalid negative access: off=-48 | 1 | __blkdev_direct_IO |
| loading | R2 is ptr_blk_flush_queue invalid variable offset: off=24, var_off=(0x0; 0x10) | 1 | blk_flush_complete_seq |
| loading | R2 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_rq_ctx_init |
| loading | R2 is ptr_bpf_array invalid variable offset: off=304, var_off=(0x0; 0x7fffffff8) | 1 | bpf_percpu_array_update |
| loading | R2 is ptr_bpf_func_info invalid variable offset: off=4, var_off=(0x0; 0x7fffffff8) | 1 | aot_address_name |
| loading | R2 is ptr_bpf_insn_aux_data invalid variable offset: off=104, var_off=(0x0; 0xfffffffff8) | 1 | states_equal |
| loading | R2 is ptr_bpf_insn_aux_data invalid variable offset: off=87, var_off=(0x0; 0xfffffffff8) | 1 | bpf_compute_live_registers |
| loading | R2 is ptr_bpf_insn_aux_data invalid variable offset: off=92, var_off=(0x0; 0xfffffffff8) | 1 | bpf_patch_insn_data |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | bpf_free_kfunc_btf_tab |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=16, var_off=(0x0; 0xffffffff8) | 1 | find_kfunc_desc_btf |
| loading | R2 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | bpf_selem_unlink_storage_nolock_misc |
| loading | R2 is ptr_bpf_map invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_push_elem |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | bpf_prepare_filter |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=96, var_off=(0x0; 0x7fffffff8) | 1 | bpf_patch_insn_single |
| loading | R2 is ptr_bpf_prog_aux invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 1 | bpf_stream_stage_commit |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | mark_btf_ld_reg |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=88, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_unknown |
| loading | R2 is ptr_bpf_stack_map invalid variable offset: off=312, var_off=(0x0; 0x7fffffff8) | 1 | stack_map_delete_elem |
| loading | R2 is ptr_bpf_trampoline invalid variable offset: off=216, var_off=(0x0; 0x3fffffffc) | 1 | __bpf_trampoline_unlink_prog |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=3310, var_off=(0x0; 0x7fffffffff0) | 1 | check_fastcall_stack_contract |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=64, var_off=(0x0; 0x3fffffffff0) | 1 | check_max_stack_depth |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=80, var_off=(0x0; 0x7fffffff8) | 1 | __add_used_map |
| loading | R2 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | process_iter_next_call |
| loading | R2 is ptr_btf_kfunc_kop_set invalid variable offset: off=0, var_off=(0x8; 0x7fffffff0) | 1 | btf_kfunc_kop_set_contains |
| loading | R2 is ptr_buffer_data_page invalid variable offset: off=16, var_off=(0x0; 0xffffffff) | 1 | rb_advance_reader |
| loading | R2 is ptr_device invalid negative access: off=-492 | 1 | acpi_init_device_object |
| loading | R2 is ptr_device_driver invalid negative access: off=-24 | 1 | platform_shutdown |
| loading | R2 is ptr_device_driver invalid negative access: off=-32 | 1 | auxiliary_bus_shutdown |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=32, var_off=(0x0; 0x3fffffffc0) | 1 | module_section_image_finalize |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=4, var_off=(0x0; 0x3fffc0) | 1 | native_kop_rel_endpoint |
| loading | R2 is ptr_elf64_shdr invalid variable offset: off=8, var_off=(0x0; 0x3fffc0) | 1 | native_kop_call_at |
| loading | R2 is ptr_folio_batch invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | filemap_get_folios_contig |
| loading | R2 is ptr_fsnotify_event invalid variable offset: off=0, var_off=(0x0; 0x3ff) | 1 | fanotify_merge |
| loading | R2 is ptr_hlist_node invalid negative access: off=-112 | 1 | __do_wait |
| loading | R2 is ptr_hlist_node invalid negative access: off=-48 | 1 | ip_fib_check_default |
| loading | R2 is ptr_inode invalid negative access: off=-220 | 1 | ext4_ext_tree_init |
| loading | R2 is ptr_inode invalid negative access: off=-40 | 1 | ext4_journalled_write_end |
| loading | R2 is ptr_inode invalid negative access: off=-52 | 1 | __track_inode |
| loading | R2 is ptr_inode invalid negative access: off=-56 | 1 | __track_range |
| loading | R2 is ptr_insn invalid variable offset: off=0, var_off=(0x0; 0x1ff) | 1 | insn_get_opcode |
| loading | R2 is ptr_irq_work invalid negative access: off=-16 | 1 | worker_for_call_rcu |
| loading | R2 is ptr_kern_ipc_perm invalid variable offset: off=288, var_off=(0x0; 0x3fffc0) | 1 | __do_semtimedop |
| loading | R2 is ptr_list_head invalid negative access: off=-36 | 1 | kmem_cache_iter_seq_start |
| loading | R2 is ptr_list_head invalid negative access: off=-56 | 1 | locks_move_blocks |
| loading | R2 is ptr_list_head invalid negative access: off=-88 | 1 | __clocksource_watchdog_kthread |
| loading | R2 is ptr_list_head invalid variable offset: off=-108, var_off=(0x0; 0x1fffffffc) | 1 | flush_workqueue_prep_pwqs |
| loading | R2 is ptr_mq_inflight invalid variable offset: off=8, var_off=(0x0; 0x4) | 1 | blk_mq_check_in_driver |
| loading | R2 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_pick_tx |
| loading | R2 is ptr_netdev_queue invalid variable offset: off=112, var_off=(0x0; 0xffffffffc0) | 1 | xps_cpus_show |
| loading | R2 is ptr_pci_dev invalid variable offset: off=1440, var_off=(0x0; 0x3fffffffc) | 1 | pci_restore_config_space_range |
| loading | R2 is ptr_pci_saved_state invalid variable offset: off=4, var_off=(0x0; 0x1ffffffff) | 1 | pci_load_saved_state |
| loading | R2 is ptr_pglist_data invalid variable offset: off=0, var_off=(0x0; 0x3ffffffffc0) | 1 | wakeup_kswapd |
| loading | R2 is ptr_pid invalid variable offset: off=8, var_off=(0x0; 0x1ffffffff0) | 1 | free_pid |
| loading | R2 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | splice_from_pipe_next |
| loading | R2 is ptr_pipe_buffer invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff8) | 1 | shmem_file_splice_read |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0x3ff8) | 1 | x86_setup_perfctr |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | lnl_latency_data |
| loading | R2 is ptr_pool_workqueue invalid variable offset: off=28, var_off=(0x0; 0x3c) | 1 | pwq_dec_nr_in_flight |
| loading | R2 is ptr_rb_node invalid negative access: off=-8 | 1 | find_vmap_area_exceed_addr_lock |
| loading | R2 is ptr_rb_node invalid negative access: off=-908 | 1 | pick_next_pushable_dl_task |
| loading | R2 is ptr_receive_queue invalid variable offset: off=0, var_off=(0x18; 0x3fffffffe0) | 1 | try_fill_recv |
| loading | R2 is ptr_sbitmap_word invalid variable offset: off=0, var_off=(0x40; 0x7fffffff80) | 1 | sbitmap_find_bit |
| loading | R2 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | change_pid |
| loading | R2 is ptr_sock_reuseport invalid variable offset: off=48, var_off=(0x0; 0x7fff8) | 1 | reuseport_resurrect |
| loading | R2 is ptr_tcp_sock invalid variable offset: off=1736, var_off=(0x0; 0xc) | 1 | tcp_accecn_process |
| loading | R2 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0xffffffff) | 1 | __hvc_poll |
| loading | R2 is ptr_udp_hslot_main invalid variable offset: off=16, var_off=(0x0; 0x1fffffffe0) | 1 | __udp4_lib_lookup |
| loading | R2 is ptr_work_struct invalid negative access: off=-8 | 1 | delayed_vfree_work |
| loading | R2 is ptr_work_struct invalid variable offset: off=0, var_off=(0xffffffffffffe000; 0x1ff8) | 1 | purge_vmap_node |
| loading | R2 must be referenced or trusted | 1 | group_sched_out |
| loading | R2 pointer &= pointer prohibited | 1 | sock_hash_update_common |
| loading | R2 pointer += pointer prohibited | 1 | proc_do_uts_string |
| loading | R2 pointer arithmetic on btf_func prohibited | 1 | load_elf_interp |
| loading | R2 pointer arithmetic on btf_func_or_null prohibited | 1 | close_pipe_on_cpu |
| loading | R2 pointer arithmetic with <<= operator prohibited | 1 | ext4_mb_seq_structs_summary_show |
| loading | R3 invalid mem access 'rdonly_mem_or_null' | 1 | text_poke_early |
| loading | R3 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | ebpfos_ptview_mm_free |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23f80; 0x7f) | 1 | get_random_u8 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x24000; 0x1f8) | 1 | get_random_u64 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x24000; 0x7e) | 1 | get_random_u16 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x24000; 0xfc) | 1 | get_random_u32 |
| loading | R3 is ptr_aa_label invalid variable offset: off=80, var_off=(0x0; 0x3fffffff8) | 1 | seq_ns_nsstacked_show |
| loading | R3 is ptr_acpi_generic_state invalid variable offset: off=16, var_off=(0x0; 0x38) | 1 | acpi_ds_result_pop |
| loading | R3 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | bio_split_io_at |
| loading | R3 is ptr_blk_mq_tag_set invalid variable offset: off=8, var_off=(0x0; 0xffff0) | 1 | blk_mq_cpu_mapped_to_hctx |
| loading | R3 is ptr_bpf_bloom_filter invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_peek_elem |
| loading | R3 is ptr_bpf_func_info invalid variable offset: off=4, var_off=(0x0; 0x7fffffff8) | 1 | bpf_verifier_subprog_name |
| loading | R3 is ptr_bpf_mprog_entry invalid variable offset: off=0, var_off=(0x0; 0x1f8) | 1 | bpf_mprog_attach |
| loading | R3 is ptr_bpf_verifier_env invalid variable offset: off=8, var_off=(0x0; 0x7fffffffff0) | 1 | add_subprog_and_kfunc |
| loading | R3 is ptr_btf_id_dtor_kfunc_tab invalid variable offset: off=0, var_off=(0x4; 0x3fffffff8) | 1 | btf_find_dtor_kfunc |
| loading | R3 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 1 | btf_struct_resolve |
| loading | R3 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | btf_resolve |
| loading | R3 is ptr_buffer_data_page invalid variable offset: off=4, var_off=(0x0; 0x1fffff) | 1 | __rb_reserve_next |
| loading | R3 is ptr_cacheinfo invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | detect_cache_attributes |
| loading | R3 is ptr_cpumap invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | matrix_alloc_area |
| loading | R3 is ptr_cpupri invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpupri_set |
| loading | R3 is ptr_device invalid negative access: off=-376 | 1 | acpi_device_set_power |
| loading | R3 is ptr_elf64_shdr invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | native_section_name |
| loading | R3 is ptr_elf64_shdr invalid variable offset: off=16, var_off=(0x0; 0x3fffffffc0) | 1 | add_kallsyms |
| loading | R3 is ptr_elf64_sym invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | native_symbol_name |
| loading | R3 is ptr_ethtool_forced_speed_map invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | ethtool_forced_speed_maps_init |
| loading | R3 is ptr_ext4_group_info invalid variable offset: off=88, var_off=(0x0; 0x4) | 1 | ext4_mb_mark_free_simple |
| loading | R3 is ptr_folio invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | wake_page_function |
| loading | R3 is ptr_fwnode_handle invalid negative access: off=-8 | 1 | pci_acpi_program_hp_params |
| loading | R3 is ptr_hrtimer_cpu_base invalid variable offset: off=0, var_off=(0xa0; 0x40) | 1 | __hrtimer_run_queues |
| loading | R3 is ptr_insn invalid variable offset: off=8, var_off=(0x0; 0xff) | 1 | insn_is_nop |
| loading | R3 is ptr_kern_ipc_perm invalid variable offset: off=288, var_off=(0x0; 0x3fffc0) | 1 | freeary |
| loading | R3 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_unmap |
| loading | R3 is ptr_list_head invalid negative access: off=-144 | 1 | trace_kprobe_on_func_entry |
| loading | R3 is ptr_list_head invalid negative access: off=-15 | 1 | netdev_adjacent_dev_enable |
| loading | R3 is ptr_list_head invalid negative access: off=-16 | 1 | unix_add_edges |
| loading | R3 is ptr_list_head invalid negative access: off=-232 | 1 | srcu_init |
| loading | R3 is ptr_list_head invalid negative access: off=-24 | 1 | __locks_wake_up_blocks |
| loading | R3 is ptr_list_head invalid negative access: off=-36 | 1 | __kmem_cache_create_args |
| loading | R3 is ptr_list_head invalid negative access: off=-56 | 1 | replace_chunk |
| loading | R3 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | pcpu_balance_workfn |
| loading | R3 is ptr_list_head invalid variable offset: off=8, var_off=(0xfffffffffffe0000; 0x1ffff) | 1 | simple_xattrs_free |
| loading | R3 is ptr_maple_copy invalid variable offset: off=0, var_off=(0x0; 0x1ff8) | 1 | cp_is_new_root |
| loading | R3 is ptr_mm_struct invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | unuse_temporary_mm |
| loading | R3 is ptr_napi_config invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | netif_set_affinity_auto |
| loading | R3 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netif_set_real_num_tx_queues |
| loading | R3 is ptr_netdev_queue invalid variable offset: off=112, var_off=(0x0; 0xffffffffc0) | 1 | traffic_class_show |
| loading | R3 is ptr_netlink_policy_dump_state invalid variable offset: off=16, var_off=(0x0; 0xffffffff0) | 1 | netlink_policy_dump_write |
| loading | R3 is ptr_pci_dev invalid variable offset: off=24, var_off=(0x10; 0x7c0) | 1 | pci_ea_init |
| loading | R3 is ptr_perf_event invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | intel_pmu_late_setup |
| loading | R3 is ptr_perf_event invalid variable offset: off=376, var_off=(0x0; 0xffffff8) | 1 | intel_pmu_enable_event |
| loading | R3 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 1 | adjust_managed_page_count |
| loading | R3 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 1 | f_getown |
| loading | R3 is ptr_pipe_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff8) | 1 | add_to_pipe |
| loading | R3 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | intel_pmu_cpu_dead |
| loading | R3 is ptr_pmu invalid variable offset: off=0, var_off=(0x400; 0x1f8) | 1 | get_data_src |
| loading | R3 is ptr_root_domain invalid variable offset: off=32, var_off=(0x0; 0x1ffffff8) | 1 | rq_attach_root |
| loading | R3 is ptr_saved invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff0) | 1 | path_openat |
| loading | R3 is ptr_scatterlist invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 1 | __sg_free_table |
| loading | R3 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | attach_pid |
| loading | R3 is ptr_simple_xattr invalid variable offset: off=8, var_off=(0x0; 0xffffffffffffffff) | 1 | simple_xattr_add |
| loading | R3 is ptr_slab_sheaf invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | kmem_cache_alloc_from_sheaf_noprof |
| loading | R3 is ptr_table_header invalid variable offset: off=12, var_off=(0x0; 0x3fffffffc) | 1 | aa_match_to_prot |
| loading | R3 is ptr_timer_base invalid variable offset: off=0, var_off=(0x0; 0xf8) | 1 | detach_if_pending |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_poll_remote |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff) | 1 | tty_prepare_flip_string |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0x1ffffffff) | 1 | uart_insert_char |
| loading | R3 is ptr_watchdog_cpu_data invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | watchdog_check_skew |
| loading | R3 is ptr_writeback_control invalid variable offset: off=48, var_off=(0x0; 0x7f8) | 1 | writeback_iter |
| loading | R3 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_del_exclusive |
| loading | R3 is ptr_xa_node invalid variable offset: off=0, var_off=(0x200; 0x78) | 1 | xas_store |
| loading | R3 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xffffffff8) | 1 | xas_get_mark |
| loading | R3 is ptr_zone invalid variable offset: off=256, var_off=(0x0; 0x3ffffffff8) | 1 | try_to_claim_block |
| loading | R3 pointer += pointer prohibited | 1 | resume_singlestep |
| loading | R3 pointer arithmetic on btf_func_or_null prohibited | 1 | pfifo_fast_peek |
| loading | R4 bitwise operator &= on pointer prohibited | 1 | arch_wb_cache_pmem |
| loading | R4 bitwise operator \|= on pointer prohibited | 1 | mutex_trylock |
| loading | R4 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | bpf_d_path |
| loading | R4 invalid mem access 'untrusted_btf_func_or_null' | 1 | tcp_update_skb_after_send |
| loading | R4 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x25c00; 0x3f8) | 1 | check_deadlock_ABBA |
| loading | R4 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | blk_update_request |
| loading | R4 is ptr_btf_record invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff0) | 1 | btf_record_find |
| loading | R4 is ptr_bucket invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | bpf_hash_map_seq_find_next |
| loading | R4 is ptr_device_driver invalid negative access: off=-96 | 1 | match_id |
| loading | R4 is ptr_ext4_group_info invalid variable offset: off=88, var_off=(0x0; 0x7fc) | 1 | mb_set_largest_free_order |
| loading | R4 is ptr_genl_small_ops invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | genl_op_from_small |
| loading | R4 is ptr_hlist_node invalid negative access: off=-40 | 1 | __fsnotify_recalc_mask |
| loading | R4 is ptr_inode invalid negative access: off=-108 | 1 | memfd_add_seals |
| loading | R4 is ptr_inode invalid negative access: off=-224 | 1 | swap_inode_data |
| loading | R4 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_map |
| loading | R4 is ptr_list_head invalid negative access: off=-16 | 1 | link_css_set |
| loading | R4 is ptr_list_head invalid negative access: off=-31 | 1 | __pause_named_trigger |
| loading | R4 is ptr_netdev_rx_queue invalid variable offset: off=168, var_off=(0x0; 0xffffffffc0) | 1 | __netif_mp_open_rxq |
| loading | R4 is ptr_rb_node invalid negative access: off=-104 | 1 | elv_rb_add |
| loading | R4 is ptr_rb_node invalid negative access: off=-48 | 1 | grab_requested_root |
| loading | R4 is ptr_rule_generation invalid variable offset: off=48, var_off=(0x0; 0x1ffffffff8) | 1 | ebpfos_rule_bind_view |
| loading | R4 is ptr_sk_buff invalid variable offset: off=0, var_off=(0x4c; 0x2) | 1 | ipv6_gro_receive |
| loading | R4 is ptr_sock invalid variable offset: off=1500, var_off=(0x0; 0x3fc) | 1 | tcp_chrono_stop |
| loading | R4 is ptr_trace_iterator invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | print_trace_fmt |
| loading | R4 is ptr_xa_node invalid variable offset: off=48, var_off=(0x0; 0x1f8) | 1 | next_uptodate_folio |
| loading | R4 max value is outside of the allowed memory range | 1 | acpi_rs_get_resource_source |
| loading | R4 pointer += pointer prohibited | 1 | __lookup_mnt |
| loading | R4 pointer ^= pointer prohibited | 1 | arp_hash |
| loading | R4 pointer arithmetic with <<= operator prohibited | 1 | wake_up_bit |
| loading | R4 pointer arithmetic with >>= operator prohibited | 1 | make_visible |
| loading | R5 !read_ok | 1 | __ext4_sb_bread_gfp |
| loading | R5 32-bit pointer arithmetic prohibited | 1 | pollwake |
| loading | R5 invalid mem access 'untrusted_ptr_or_null_' | 1 | orc_sort_swap |
| loading | R5 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | napi_skb_cache_get_bulk |
| loading | R5 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | __bio_advance |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=340, var_off=(0x0; 0xfffffffff8) | 1 | bpf_jit_find_kfunc_model |
| loading | R5 is ptr_bpf_line_info invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | bpf_prog_fill_jited_linfo |
| loading | R5 is ptr_bpf_verifier_log invalid variable offset: off=36, var_off=(0x0; 0x3ff) | 1 | bpf_verifier_vlog |
| loading | R5 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | env_stack_push |
| loading | R5 is ptr_bts_buffer invalid variable offset: off=80, var_off=(0x0; 0x1fffffffe0) | 1 | bts_buffer_reset |
| loading | R5 is ptr_buffer_data_page invalid variable offset: off=16, var_off=(0x0; 0xffffffff) | 1 | rb_iter_head_event |
| loading | R5 is ptr_cea_exception_stacks invalid negative access: off=-16 | 1 | get_stack_info_noinstr |
| loading | R5 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ff8) | 1 | x86_match_cpu |
| loading | R5 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 1 | filemap_get_read_batch |
| loading | R5 is ptr_hlist_node invalid negative access: off=-24 | 1 | ping_lookup |
| loading | R5 is ptr_hlist_node invalid negative access: off=-8 | 1 | propagate_mnt |
| loading | R5 is ptr_inode invalid negative access: off=-144 | 1 | ext4_fileattr_set |
| loading | R5 is ptr_list_head invalid negative access: off=-16 | 1 | plist_del |
| loading | R5 is ptr_list_head invalid negative access: off=-8 | 1 | plist_add |
| loading | R5 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | ext4_finish_bio |
| loading | R5 is ptr_metadata_dst invalid variable offset: off=0, var_off=(0x0; 0x1f8) | 1 | __metadata_dst_init |
| loading | R5 is ptr_net_device invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | dev_addr_mod |
| loading | R5 is ptr_netdev_queue invalid variable offset: off=112, var_off=(0x0; 0xffffc0) | 1 | __netif_set_xps_queue |
| loading | R5 is ptr_netdev_rx_queue invalid variable offset: off=160, var_off=(0x0; 0x7fffffffc0) | 1 | dev_get_min_mp_channel_count |
| loading | R5 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | page_pool_refill_alloc_cache |
| loading | R5 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | cgroup_pidlist_find |
| loading | R5 is ptr_pipe_buffer invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff8) | 1 | copy_splice_read |
| loading | R5 is ptr_sem_array invalid variable offset: off=288, var_off=(0x0; 0x3fffc0) | 1 | sem_unlock |
| loading | R5 is ptr_sk_msg invalid variable offset: off=24, var_off=(0x0; 0x1ffffff8) | 1 | sk_psock_msg_verdict |
| loading | R5 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_poll_wait |
| loading | R5 is ptr_ucounts invalid variable offset: off=152, var_off=(0x0; 0x7fffffff8) | 1 | is_rlimit_overlimit |
| loading | R5 is ptr_ucounts invalid variable offset: off=56, var_off=(0x0; 0x7fffffff8) | 1 | dec_ucount |
| loading | R5 min value is negative, either use unsigned index or do a if (index >=0) check. | 1 | udp_gro_receive |
| loading | R5 pointer += pointer prohibited | 1 | lookup_mountpoint |
| loading | R5 pointer arithmetic with <<= operator prohibited | 1 | unix_dgram_peer_wake_relay |
| loading | R6 bitwise operator \|= on pointer prohibited | 1 | rwsem_down_read_slowpath |
| loading | R6 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | __apply_to_page_range |
| loading | R6 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | __alloc_skb |
| loading | R6 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | ebpfos_ptview_irq_enter |
| loading | R6 is ptr_acpi_table_desc invalid variable offset: off=16, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_parse_fadt |
| loading | R6 is ptr_bpf_mprog_bundle invalid variable offset: off=7, var_off=(0x0; 0x3f8) | 1 | bpf_mprog_detach |
| loading | R6 is ptr_callback_head invalid negative access: off=-16 | 1 | __free_by_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-2152 | 1 | delayed_put_task_struct |
| loading | R6 is ptr_callback_head invalid negative access: off=-256 | 1 | deferred_put_nlk_sk |
| loading | R6 is ptr_device invalid negative access: off=-64 | 1 | pci_device_remove |
| loading | R6 is ptr_dx_frame invalid negative access: off=-8 | 1 | ext4_htree_next_block |
| loading | R6 is ptr_elf64_shdr invalid variable offset: off=32, var_off=(0x0; 0x3fffffffc0) | 1 | simplify_symbols |
| loading | R6 is ptr_elf64_shdr invalid variable offset: off=4, var_off=(0x0; 0x3fffffffc0) | 1 | native_kop_preserving_alternatives |
| loading | R6 is ptr_elf64_shdr invalid variable offset: off=8, var_off=(0x0; 0x3fffffffc0) | 1 | layout_symtab |
| loading | R6 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_set_entry |
| loading | R6 is ptr_fanotify_event invalid variable offset: off=1, var_off=(0x0; 0x3ff) | 1 | fanotify_event_len |
| loading | R6 is ptr_hlist_node invalid negative access: off=-160 | 1 | find_inode_nowait |
| loading | R6 is ptr_hlist_node invalid negative access: off=-80 | 1 | console_device |
| loading | R6 is ptr_hlist_node invalid variable offset: off=-56, var_off=(0x0; 0x1ffffff8) | 1 | trace_rb_cpu_prepare |
| loading | R6 is ptr_hrtimer invalid negative access: off=-128 | 1 | tcp_compressed_ack_kick |
| loading | R6 is ptr_hrtimer invalid negative access: off=-16 | 1 | tick_nohz_handler |
| loading | R6 is ptr_inode invalid negative access: off=-16 | 1 | proc_pid_make_base_inode |
| loading | R6 is ptr_inode invalid negative access: off=-24 | 1 | ovl_inode_init |
| loading | R6 is ptr_inode invalid negative access: off=-48 | 1 | proc_get_inode |
| loading | R6 is ptr_inode invalid negative access: off=-552 | 1 | bdev_fput |
| loading | R6 is ptr_inode invalid negative access: off=-72 | 1 | proc_pid_make_inode |
| loading | R6 is ptr_kobject invalid negative access: off=-160 | 1 | blk_mq_hw_sysfs_release |
| loading | R6 is ptr_kthread_work invalid negative access: off=-120 | 1 | pwq_release_workfn |
| loading | R6 is ptr_list_head invalid negative access: off=-14 | 1 | __netdev_adjacent_dev_remove |
| loading | R6 is ptr_list_head invalid negative access: off=-256 | 1 | blk_mq_alloc_and_init_hctx |
| loading | R6 is ptr_list_head invalid negative access: off=-56 | 1 | device_links_flush_sync_list |
| loading | R6 is ptr_list_head invalid negative access: off=-64 | 1 | timerfd_clock_was_set |
| loading | R6 is ptr_netdev_queue invalid variable offset: off=144, var_off=(0x0; 0xffffc0) | 1 | __qdisc_run |
| loading | R6 is ptr_page_pool invalid variable offset: off=8, var_off=(0x0; 0xffffffff8) | 1 | __page_pool_alloc_netmems_slow |
| loading | R6 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | __splice_from_pipe |
| loading | R6 is ptr_rb_node invalid negative access: off=-136 | 1 | vma_interval_tree_remove |
| loading | R6 is ptr_rb_node invalid negative access: off=-32 | 1 | anon_vma_interval_tree_remove |
| loading | R6 is ptr_scatterlist invalid negative access: off=-32 | 1 | skb_to_sgvec |
| loading | R6 is ptr_sched_entity invalid negative access: off=-108 | 1 | update_curr |
| loading | R6 is ptr_sem_array invalid variable offset: off=0, var_off=(0x38; 0x7fffc0) | 1 | do_smart_update |
| loading | R6 is ptr_signal_struct invalid variable offset: off=248, var_off=(0x0; 0xffffffff0) | 1 | get_cpu_itimer |
| loading | R6 is ptr_sk_msg invalid variable offset: off=44, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_trim |
| loading | R6 is ptr_task_struct invalid variable offset: off=0, var_off=(0x580; 0x78) | 1 | arm_timer |
| loading | R6 is ptr_task_struct invalid variable offset: off=2432, var_off=(0x0; 0x7fffffff8) | 1 | ptrace_set_debugreg |
| loading | R6 is ptr_timer_list invalid negative access: off=-2184 | 1 | wake_oom_reaper |
| loading | R6 is ptr_timer_list invalid negative access: off=-44 | 1 | est_timer |
| loading | R6 is ptr_timer_list invalid negative access: off=-48 | 1 | neigh_timer_handler |
| loading | R6 is ptr_timer_list invalid negative access: off=-976 | 1 | tcp_keepalive_timer |
| loading | R6 is ptr_tracepoint_func invalid negative access: off=-8 | 1 | tracepoint_probe_unregister |
| loading | R6 is ptr_vfsmount invalid negative access: off=-16 | 1 | init_mount_tree |
| loading | R6 is ptr_wake_q_node invalid negative access: off=-1784 | 1 | wake_up_q |
| loading | R6 is ptr_work_struct invalid negative access: off=-16 | 1 | ext4_end_io_rsv_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-20 | 1 | css_release_work_fn |
| loading | R6 is ptr_work_struct invalid negative access: off=-4 | 1 | irq_affinity_notify |
| loading | R6 is ptr_work_struct invalid negative access: off=-416 | 1 | module_section_image_free_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-56 | 1 | entry_release_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-72 | 1 | virtnet_config_changed_work |
| loading | R6 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_add_exclusive |
| loading | R6 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xfffffffffffffff8) | 1 | __radix_tree_replace |
| loading | R6 pointer += pointer prohibited | 1 | pfn_range_intersects_zones |
| loading | R6 pointer arithmetic with <<= operator prohibited | 1 | folio_copy |
| loading | R6 pointer arithmetic with >>= operator prohibited | 1 | shmem_add_to_page_cache |
| loading | R7 bitwise operator \|= on pointer prohibited | 1 | cp_dst_to_slots |
| loading | R7 invalid mem access 'btf_func_or_null' | 1 | blk_mq_alloc_sched_ctx_batch |
| loading | R7 invalid mem access 'rdonly_mem_or_null' | 1 | strlcat |
| loading | R7 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | intel_pmu_disable_event_ext |
| loading | R7 is ptr_bio invalid negative access: off=-36 | 1 | ioend_writeback_end_bio |
| loading | R7 is ptr_bpf_insn_aux_data invalid variable offset: off=0, var_off=(0x0; 0xfffffffff8) | 1 | update_loop_inline_state |
| loading | R7 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_fixup_kfunc_call |
| loading | R7 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | __check_reg_arg |
| loading | R7 is ptr_bpf_verifier_env invalid variable offset: off=4312, var_off=(0x0; 0x7fffffffff0) | 1 | grow_stack_state |
| loading | R7 is ptr_callback_head invalid negative access: off=-32 | 1 | percpu_ref_switch_to_atomic_rcu |
| loading | R7 is ptr_callback_head invalid negative access: off=-376 | 1 | __sk_destruct |
| loading | R7 is ptr_device invalid negative access: off=-11 | 1 | virtio_dev_remove |
| loading | R7 is ptr_device invalid negative access: off=-12 | 1 | pci_acpi_setup |
| loading | R7 is ptr_fsnotify_mark invalid negative access: off=-24 | 1 | audit_mark_handle_event |
| loading | R7 is ptr_hlist_node invalid negative access: off=-104 | 1 | find_positive_dentry |
| loading | R7 is ptr_hlist_node invalid negative access: off=-136 | 1 | find_inode_fast |
| loading | R7 is ptr_hlist_node invalid negative access: off=-160 | 1 | find_inode |
| loading | R7 is ptr_hrtimer invalid negative access: off=-384 | 1 | hrtick |
| loading | R7 is ptr_hrtimer invalid negative access: off=-4 | 1 | dl_task_timer |
| loading | R7 is ptr_hrtimer invalid negative access: off=-84 | 1 | inactive_task_timer |
| loading | R7 is ptr_inet_ehash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __inet_check_established |
| loading | R7 is ptr_inode invalid negative access: off=-16 | 1 | proc_sys_evict_inode |
| loading | R7 is ptr_inode invalid negative access: off=-164 | 1 | ext4_orphan_add |
| loading | R7 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_set_redirect |
| loading | R7 is ptr_inode invalid negative access: off=-40 | 1 | ext4_dio_write_end_io |
| loading | R7 is ptr_inode invalid negative access: off=-52 | 1 | ext4_fc_write_inode_data |
| loading | R7 is ptr_inode invalid negative access: off=-80 | 1 | shmem_evict_inode |
| loading | R7 is ptr_inode invalid negative access: off=-96 | 1 | shmem_recalc_inode |
| loading | R7 is ptr_irq_work invalid negative access: off=-24 | 1 | perf_pending_irq |
| loading | R7 is ptr_irq_work invalid negative access: off=-48 | 1 | perf_pending_disable |
| loading | R7 is ptr_kobject invalid negative access: off=-24 | 1 | pci_slot_release |
| loading | R7 is ptr_list_head invalid negative access: off=-104 | 1 | rt_flush_dev |
| loading | R7 is ptr_list_head invalid negative access: off=-16 | 1 | do_change_type |
| loading | R7 is ptr_list_head invalid negative access: off=-216 | 1 | loop_process_work |
| loading | R7 is ptr_list_head invalid negative access: off=-304 | 1 | perf_event_modify_attr |
| loading | R7 is ptr_list_head invalid negative access: off=-64 | 1 | copy_tree |
| loading | R7 is ptr_list_head invalid negative access: off=-88 | 1 | inode_lru_isolate |
| loading | R7 is ptr_list_head invalid negative access: off=-92 | 1 | hvc_get_by_index |
| loading | R7 is ptr_llist_node invalid negative access: off=-32 | 1 | cleanup_net |
| loading | R7 is ptr_net invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | __unix_insert_socket |
| loading | R7 is ptr_net_device invalid variable offset: off=128, var_off=(0x0; 0x7fffffff8) | 1 | reset_xps_maps |
| loading | R7 is ptr_netdev_queue invalid variable offset: off=-80, var_off=(0x0; 0xffffffffc0) | 1 | netdev_unbind_all_sb_channels |
| loading | R7 is ptr_netdev_queue invalid variable offset: off=132, var_off=(0x0; 0xffffc0) | 1 | __dev_direct_xmit |
| loading | R7 is ptr_page invalid variable offset: off=0, var_off=(0x0; 0x3ffffc0) | 1 | bio_free_pages |
| loading | R7 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | splice_to_socket |
| loading | R7 is ptr_pnp_driver invalid negative access: off=-24 | 1 | card_remove_first |
| loading | R7 is ptr_rb_node invalid negative access: off=-40 | 1 | __is_local_mountpoint |
| loading | R7 is ptr_rt_rq invalid negative access: off=-384 | 1 | enqueue_top_rt_rq |
| loading | R7 is ptr_sigqueue invalid negative access: off=-24 | 1 | posixtimer_sig_ignore |
| loading | R7 is ptr_sk_msg invalid variable offset: off=44, var_off=(0x0; 0x1fffffffe0) | 1 | sk_msg_zerocopy_from_iter |
| loading | R7 is ptr_sock invalid variable offset: off=1636, var_off=(0x0; 0x4) | 1 | tcp_ecn_received_counters |
| loading | R7 is ptr_timer_list invalid negative access: off=-936 | 1 | tcp_delack_timer |
| loading | R7 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | get_total_entries_cpu |
| loading | R7 is ptr_ubuf_info invalid negative access: off=-40 | 1 | msg_zerocopy_complete |
| loading | R7 is ptr_udp_hslot invalid variable offset: off=8, var_off=(0x0; 0xffff0) | 1 | udp_unhash4 |
| loading | R7 is ptr_work_struct invalid negative access: off=-42 | 1 | aio_poll_complete_work |
| loading | R7 is ptr_work_struct invalid negative access: off=-48 | 1 | srcu_invoke_callbacks |
| loading | R7 is ptr_work_struct invalid negative access: off=-8 | 1 | sync_rcu_do_polled_gp |
| loading | R7 pointer += pointer prohibited | 1 | bpf_selem_link_map |
| loading | R8 32-bit pointer arithmetic prohibited | 1 | skb_checksum_trimmed |
| loading | R8 invalid mem access 'untrusted_btf_func' | 1 | tcp_simple_retransmit |
| loading | R8 is ptr_Qdisc invalid variable offset: off=512, var_off=(0x0; 0xffc0) | 1 | pfifo_fast_enqueue |
| loading | R8 is ptr___percpu_layout invalid variable offset: off=24, var_off=(0x0; 0xffffffff8) | 1 | __napi_build_skb |
| loading | R8 is ptr_acpi_table_mrrm invalid variable offset: off=8, var_off=(0x0; 0x1ffff) | 1 | acpi_parse_mrrm |
| loading | R8 is ptr_acpi_walk_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | acpi_ds_obj_stack_pop_and_delete |
| loading | R8 is ptr_bio_vec invalid variable offset: off=-8, var_off=(0x0; 0xffff0) | 1 | bio_iov_iter_align_down |
| loading | R8 is ptr_bpf_aot_record invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff8) | 1 | aot_record |
| loading | R8 is ptr_bpf_tcp_iter_batch_item invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | bpf_iter_tcp_put_batch |
| loading | R8 is ptr_bpf_udp_iter_batch_item invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | bpf_iter_udp_put_batch |
| loading | R8 is ptr_btf_decl_tag_index invalid variable offset: off=8, var_off=(0x0; 0x7fffffff0) | 1 | btf_find_next_decl_tag |
| loading | R8 is ptr_btf_kfunc_set_tab invalid variable offset: off=368, var_off=(0x0; 0x7f8) | 1 | __btf_kfunc_is_allowed |
| loading | R8 is ptr_callback_head invalid negative access: off=-32 | 1 | rcu_sync_func |
| loading | R8 is ptr_device invalid negative access: off=-376 | 1 | acpi_device_get_power |
| loading | R8 is ptr_device_driver invalid negative access: off=-88 | 1 | pci_device_probe |
| loading | R8 is ptr_ext4_ext_path invalid variable offset: off=32, var_off=(0x0; 0x3ffff0) | 1 | ext4_ext_insert_extent |
| loading | R8 is ptr_ext4_xattr_entry invalid variable offset: off=0, var_off=(0x0; 0x1fc) | 1 | ext4_xattr_inode_dec_ref_all |
| loading | R8 is ptr_fnhe_hash_bucket invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | find_exception |
| loading | R8 is ptr_func_instance invalid variable offset: off=40, var_off=(0x0; 0x7fffffff8) | 1 | alloc_frame_masks |
| loading | R8 is ptr_gro_node invalid variable offset: off=0, var_off=(0x0; 0xf8) | 1 | dev_gro_receive |
| loading | R8 is ptr_hlist_node invalid negative access: off=-104 | 1 | simple_empty |
| loading | R8 is ptr_hlist_node invalid negative access: off=-136 | 1 | iterate_supers_type |
| loading | R8 is ptr_hlist_node invalid negative access: off=-152 | 1 | __do_SAK |
| loading | R8 is ptr_hlist_node invalid negative access: off=-20 | 1 | __vector_cleanup |
| loading | R8 is ptr_hlist_node invalid negative access: off=-312 | 1 | resend_irqs |
| loading | R8 is ptr_hlist_node invalid negative access: off=-8 | 1 | propagate_mount_busy |
| loading | R8 is ptr_hrtimer invalid negative access: off=-156 | 1 | posix_timer_fn |
| loading | R8 is ptr_inode invalid negative access: off=-24 | 1 | ovl_set_redirect |
| loading | R8 is ptr_inode invalid negative access: off=-56 | 1 | proc_pident_instantiate |
| loading | R8 is ptr_inode invalid negative access: off=-616 | 1 | bdev_alloc |
| loading | R8 is ptr_inode invalid negative access: off=-656 | 1 | __folio_end_writeback |
| loading | R8 is ptr_inode invalid negative access: off=-8 | 1 | proc_ns_instantiate |
| loading | R8 is ptr_inode invalid negative access: off=-80 | 1 | __track_dentry_update |
| loading | R8 is ptr_irq_domain invalid variable offset: off=176, var_off=(0x0; 0x7fffffff8) | 1 | irq_domain_associate_locked |
| loading | R8 is ptr_irq_work invalid negative access: off=-8 | 1 | pid_list_refill_irq |
| loading | R8 is ptr_list_head invalid negative access: off=-496 | 1 | perf_pmu_unregister |
| loading | R8 is ptr_list_head invalid negative access: off=-560 | 1 | __wakeup_flusher_threads_bdi |
| loading | R8 is ptr_list_head invalid negative access: off=-64 | 1 | umount_tree |
| loading | R8 is ptr_list_head invalid negative access: off=-72 | 1 | move_expired_inodes |
| loading | R8 is ptr_list_head invalid negative access: off=-8 | 1 | shrink_folio_list |
| loading | R8 is ptr_list_head invalid negative access: off=-96 | 1 | css_task_iter_advance |
| loading | R8 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc0) | 1 | __iomap_read_end_io |
| loading | R8 is ptr_mem_cgroup_per_node invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | lruvec_lru_size |
| loading | R8 is ptr_napi_struct invalid negative access: off=-80 | 1 | process_backlog |
| loading | R8 is ptr_net_device invalid variable offset: off=64, var_off=(0x0; 0x3fc) | 1 | netdev_set_tc_queue |
| loading | R8 is ptr_netdev_queue invalid variable offset: off=-80, var_off=(0x0; 0xffffffffc0) | 1 | netdev_unbind_sb_channel |
| loading | R8 is ptr_netdev_queue invalid variable offset: off=132, var_off=(0x0; 0xffffffffc0) | 1 | virtnet_tx_resume |
| loading | R8 is ptr_netdev_queue invalid variable offset: off=16, var_off=(0x0; 0xffffffffc0) | 1 | mq_graft |
| loading | R8 is ptr_netdev_rx_queue invalid variable offset: off=144, var_off=(0x0; 0xffffffffc0) | 1 | netdev_nl_queue_fill_one |
| loading | R8 is ptr_pipe_buffer invalid variable offset: off=12, var_off=(0x0; 0x3ffffffff8) | 1 | iter_file_splice_write |
| loading | R8 is ptr_pipe_buffer invalid variable offset: off=16, var_off=(0x0; 0x3ffffffff8) | 1 | splice_folio_into_pipe |
| loading | R8 is ptr_poll_table_entry invalid negative access: off=-16 | 1 | poll_freewait |
| loading | R8 is ptr_rb_node invalid negative access: off=-16 | 1 | insert_vmap_area |
| loading | R8 is ptr_rb_node invalid negative access: off=-8 | 1 | bdi_get_by_id |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-392 | 1 | dl_rq_change_utilization |
| loading | R8 is ptr_scm_fp_list invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | __scm_destroy |
| loading | R8 is ptr_scm_fp_list invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | __scm_send |
| loading | R8 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x100; 0x78) | 1 | set_process_cpu_timer |
| loading | R8 is ptr_timer_list invalid negative access: off=-40 | 1 | kthread_delayed_work_timer_fn |
| loading | R8 is ptr_work_struct invalid negative access: off=-220 | 1 | sk_psock_destroy |
| loading | R8 is ptr_work_struct invalid negative access: off=-32 | 1 | sk_psock_backlog |
| loading | R8 is ptr_work_struct invalid negative access: off=-52 | 1 | css_killed_work_fn |
| loading | R8 is ptr_work_struct invalid negative access: off=-8 | 1 | process_srcu |
| loading | R8 is ptr_work_struct invalid negative access: off=-90 | 1 | serial_8250_overrun_backoff_work |
| loading | R8 max value is outside of the allowed memory range | 1 | ident_p4d_init |
| loading | R8 pointer += pointer prohibited | 1 | super_lock |
| loading | R8 pointer arithmetic with >>= operator prohibited | 1 | get_mountpoint |
| loading | R9 invalid mem access 'untrusted_btf_func' | 1 | tcp_write_queue_purge |
| loading | R9 is ptr_bio_vec invalid variable offset: off=8, var_off=(0x0; 0xffffffff0) | 1 | bio_copy_data_iter |
| loading | R9 is ptr_bpf_insn_aux_data invalid variable offset: off=0, var_off=(0x0; 0xfc) | 1 | bpf_prune_dead_branches |
| loading | R9 is ptr_bpf_insn_aux_data invalid variable offset: off=100, var_off=(0x0; 0xfffffffff8) | 1 | compute_scc_callchain |
| loading | R9 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | try_match_pkt_pointers |
| loading | R9 is ptr_ext4_ext_path invalid variable offset: off=16, var_off=(0x0; 0x3ffff0) | 1 | ext4_split_extent_at |
| loading | R9 is ptr_ext4_super_block invalid variable offset: off=0, var_off=(0x200; 0x7f) | 1 | ext4_sb_setparams |
| loading | R9 is ptr_gro_node invalid variable offset: off=16, var_off=(0x0; 0x18) | 1 | __gro_flush |
| loading | R9 is ptr_hlist_node invalid negative access: off=-104 | 1 | find_next_child |
| loading | R9 is ptr_hlist_node invalid negative access: off=-160 | 1 | find_inode_rcu |
| loading | R9 is ptr_hlist_node invalid negative access: off=-40 | 1 | console_flush_all |
| loading | R9 is ptr_hlist_node invalid negative access: off=-8 | 1 | eventpoll_release_file |
| loading | R9 is ptr_inode invalid negative access: off=-176 | 1 | ext4_ind_remove_space |
| loading | R9 is ptr_list_head invalid negative access: off=-104 | 1 | evict_inodes |
| loading | R9 is ptr_list_head invalid negative access: off=-144 | 1 | perf_mmap_close |
| loading | R9 is ptr_list_head invalid negative access: off=-32 | 1 | elevator_find_get |
| loading | R9 is ptr_list_head invalid negative access: off=-56 | 1 | seccomp_notify_detach |
| loading | R9 is ptr_list_head invalid negative access: off=-72 | 1 | writeback_sb_inodes |
| loading | R9 is ptr_netdev_queue invalid variable offset: off=132, var_off=(0x0; 0xffffffffc0) | 1 | virtnet_tx_pause |
| loading | R9 is ptr_poll_table_struct invalid variable offset: off=0, var_off=(0x30; 0x3c0) | 1 | __pollwait |
| loading | R9 is ptr_rb_node invalid negative access: off=-16 | 1 | reclaim_list_global |
| loading | R9 is ptr_rb_node invalid negative access: off=-24 | 1 | mount_too_revealing |
| loading | R9 is ptr_saved invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff0) | 1 | pick_link |
| loading | R9 is ptr_signal_struct invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff0) | 1 | set_cpu_itimer |
| loading | R9 is ptr_sk_msg invalid variable offset: off=-32, var_off=(0x0; 0x1fffffffe0) | 1 | sk_psock_skb_ingress_enqueue |
| loading | R9 is ptr_trace_pid_list invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | trace_pid_list_set |
| loading | R9 is ptr_tracepoint_func invalid negative access: off=-8 | 1 | tracepoint_add_func |
| loading | R9 is ptr_upper_chunk invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | trace_pid_list_clear |
| loading | R9 is ptr_work_struct invalid negative access: off=-16 | 1 | ext4_discard_work |
| loading | R9 is ptr_work_struct invalid negative access: off=-96 | 1 | virtnet_rx_dim_work |
| loading | R9 pointer &= pointer prohibited | 1 | sock_map_update_common |
| loading | R9 pointer += pointer prohibited | 1 | pgdat_balanced |
| loading | R9 pointer arithmetic with <<= operator prohibited | 1 | rb_alloc_aux |
| loading | access beyond struct (anon) at off 0 size 8 | 1 | clear_tasks_mm_cpumask |
| loading | access beyond struct bpf_map at off 368 size 8 | 1 | arena_map_mmap |
| loading | access beyond struct bpf_map at off 452 size 4 | 1 | bpf_struct_ops_map_delete_elem |
| loading | access beyond struct callback_head at off 16 size 8 | 1 | posix_cpu_timers_work |
| loading | access beyond struct cgroup_subsys_state at off 212 size 4 | 1 | mem_cgroup_private_id_get_online |
| loading | access beyond struct cgroup_subsys_state at off 416 size 8 | 1 | mem_cgroup_css_reset |
| loading | access beyond struct device at off 1264 size 4 | 1 | pci_release_dev |
| loading | access beyond struct hlist_node at off 96 size 4 | 1 | bpf_iter_unix_batch |
| loading | access beyond struct hlist_nulls_node at off 24 size 4 | 1 | inet_twsk_purge |
| loading | access beyond struct inode at off 592 size 4 | 1 | ext4_mb_mark_pa_deleted |
| loading | access beyond struct irq_work at off 80 size 4 | 1 | rb_wake_up_waiters |
| loading | access beyond struct list_head at off 1120 size 8 | 1 | netdev_rx_mode_work |
| loading | access beyond struct list_head at off 136 size 8 | 1 | device_shutdown |
| loading | access beyond struct list_head at off 156 size 4 | 1 | mark_mounts_for_expiry |
| loading | access beyond struct list_head at off 16 size 8 | 1 | workqueue_init_topology |
| loading | access beyond struct list_head at off 1688 size 8 | 1 | unregister_netdevice_many_notify |
| loading | access beyond struct list_head at off 1720 size 8 | 1 | call_netdevice_register_net_notifiers |
| loading | access beyond struct list_head at off 20 size 4 | 1 | __remove_nexthop |
| loading | access beyond struct list_head at off 232 size 4 | 1 | find_attach |
| loading | access beyond struct list_head at off 24 size 4 | 1 | mmb_sync |
| loading | access beyond struct list_head at off 28 size 4 | 1 | dev_map_notification |
| loading | access beyond struct list_head at off 32 size 8 | 1 | acpi_turn_off_unused_power_resources |
| loading | access beyond struct list_head at off 40 size 8 | 1 | __next_ns |
| loading | access beyond struct list_head at off 48 size 4 | 1 | sync_inodes_sb |
| loading | access beyond struct list_head at off 60 size 4 | 1 | shmem_unuse |
| loading | access beyond struct list_head at off 792 size 4 | 1 | dev_deactivate_many |
| loading | access beyond struct list_head at off 872 size 8 | 1 | __linkwatch_run_queue |
| loading | access beyond struct list_head at off 984 size 4 | 1 | tcp_sk_exit_batch |
| loading | access beyond struct percpu_ref at off 72 size 4 | 1 | css_killed_ref_fn |
| loading | access beyond struct perf_event at off 2032 size 8 | 1 | bp_constraints_lock |
| loading | access beyond struct sbitmap_word at off 192 size 8 | 1 | sbitmap_resize |
| loading | access beyond struct sk_buff at off 208 size 4 | 1 | kfree_skbmem |
| loading | access beyond struct sock at off 768 size 8 | 1 | netlink_overrun |
| loading | access beyond struct sock at off 776 size 8 | 1 | unix_autobind |
| loading | access beyond struct sock at off 936 size 4 | 1 | scm_stat_add |
| loading | access beyond struct sock at off 944 size 8 | 1 | netlink_dump |
| loading | access beyond struct sock at off 956 size 4 | 1 | inet_csk_reqsk_queue_hash_add |
| loading | access beyond struct timer_list at off 40 size 4 | 1 | entropy_timer |
| loading | access beyond struct timer_list at off 44 size 4 | 1 | ip_expire |
| loading | access beyond struct uart_port at off 604 size 4 | 1 | serial8250_start_tx |
| loading | access beyond struct work_struct at off 32 size 8 | 1 | flush_to_ldisc |
| loading | access beyond struct work_struct at off 64 size 8 | 1 | rht_deferred_worker |
| loading | arg#0 pointer type STRUCT folio must point to scalar, or struct with scalar | 1 | ext4_dirty_journalled_data |
| loading | arg#0 pointer type STRUCT irq_data must point to scalar, or struct with scalar | 1 | hpet_clkevt_msi_resume |
| loading | arg#0 pointer type STRUCT prog_test_ref_kfunc must point to scalar, or struct with scalar | 1 | bpf_kfunc_call_test_release_dtor |
| loading | arg#0 reference type('STRUCT console') is ambiguous | 1 | try_enable_preferred_console |
| loading | arg#0 reference type('UNKNOWN (anon)') candidate matching error: -22 | 1 | bpf_iter_init_seq_net |
| loading | arg#1 reference type('STRUCT console') is ambiguous | 1 | show_console_dev |
| loading | arg#1 reference type('STRUCT irq_info') is ambiguous | 1 | serial8250_interrupt |
| loading | arg#2 has pointer tag, but is not a pointer type | 1 | check_cand_cache |
| loading | arg#3 has pointer tag, but is not a pointer type | 1 | adjust_scalar_min_max_vals |
| loading | arg#5 has pointer tag, but is not a pointer type | 1 | arg_track_join |
| loading | cannot access ptr member host with moff 0 in struct address_space with off 0 size 4 | 1 | dup_mmap |
| loading | cannot access ptr member pprev with moff 8 in struct hlist_node with off 8 size 4 | 1 | get_proc_net |
| loading | cannot access ptr member t_journal with moff 0 in struct transaction_s with off 0 size 4 | 1 | __jbd2_journal_unreserve_handle |
| loading | dereference of modified percpu_ptr_ ptr R1 off=256 disallowed | 1 | fixup_irqs |
| loading | dereference of modified percpu_ptr_or_null_ ptr R1 off=1 disallowed | 1 | refresh_cpu_vm_stats |
| loading | infinite loop detected at insn 1082 | 1 | early_root_info_init |
| loading | infinite loop detected at insn 1090 | 1 | amd_postcore_init |
| loading | infinite loop detected at insn 1093 | 1 | __initstub__kmod_amd_bus__343_412_amd_postcore_init2 |
| loading | infinite loop detected at insn 122 | 1 | do_setitimer |
| loading | infinite loop detected at insn 13 | 1 | locks_dump_ctx_list |
| loading | infinite loop detected at insn 213 | 1 | acpi_power_get_inferred_state |
| loading | infinite loop detected at insn 227 | 1 | show_all_workqueues |
| loading | infinite loop detected at insn 360 | 1 | show_pwq |
| loading | infinite loop detected at insn 39 | 1 | acpi_power_off_list |
| loading | infinite loop detected at insn 42 | 1 | acpi_power_on_list |
| loading | infinite loop detected at insn 47 | 1 | update_tracer_options |
| loading | infinite loop detected at insn 49 | 1 | seq_buf_do_printk |
| loading | infinite loop detected at insn 52 | 1 | setup_boot_kprobe_events |
| loading | infinite loop detected at insn 55 | 1 | tracing_wait_pipe |
| loading | infinite loop detected at insn 62 | 1 | tcp_recv_skb |
| loading | infinite loop detected at insn 631 | 1 | tcp_recvmsg_locked |
| loading | infinite loop detected at insn 69 | 1 | dequeue_signal |
| loading | invalid access to memory, mem_size=1 off=0 size=15 | 1 | insn_fetch_from_user_inatomic |
| loading | invalid access to memory, mem_size=1 off=1 size=4 | 1 | __recover_optprobed_insn |
| loading | invalid access to memory, mem_size=1 off=20 size=1 | 1 | serial_show |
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
| loading | invalid access to memory, mem_size=16 off=32 size=2 | 1 | rtnl_calcit |
| loading | invalid access to memory, mem_size=16 off=32 size=8 | 1 | intel_pmu_lbr_restore |
| loading | invalid access to memory, mem_size=160 off=160 size=1 | 1 | ext4_inode_csum |
| loading | invalid access to memory, mem_size=160 off=160 size=8 | 1 | workqueue_sysfs_register |
| loading | invalid access to memory, mem_size=160 off=184 size=8 | 1 | sg_pool_alloc |
| loading | invalid access to memory, mem_size=168 off=168 size=8 | 1 | rethook_trampoline_handler |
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
| loading | invalid access to memory, mem_size=2387 off=2387 size=1 | 1 | acpi_ut_match_predefined_method |
| loading | invalid access to memory, mem_size=24 off=24 size=1 | 1 | ovl_get_index_name_fh |
| loading | invalid access to memory, mem_size=24 off=32 size=8 | 1 | acpi_eval_osc |
| loading | invalid access to memory, mem_size=24 off=40 size=8 | 1 | update_protect_slice |
| loading | invalid access to memory, mem_size=24 off=48 size=4 | 1 | vfs_dedupe_file_range |
| loading | invalid access to memory, mem_size=24 off=620 size=4 | 1 | perf_event_groups_first |
| loading | invalid access to memory, mem_size=256 off=-108 size=4 | 1 | remove_entity_load_avg |
| loading | invalid access to memory, mem_size=256 off=256 size=1 | 1 | reserve_mem_find_by_name_nolock |
| loading | invalid access to memory, mem_size=256 off=256 size=4 | 1 | hpet_clkevt_set_state_periodic |
| loading | invalid access to memory, mem_size=256 off=256 size=8 | 1 | __mem_cgroup_uncharge_folios |
| loading | invalid access to memory, mem_size=256 off=280 size=8 | 1 | count_semcnt |
| loading | invalid access to memory, mem_size=2560 off=2576 size=8 | 1 | copy_xstate_to_uabi_buf |
| loading | invalid access to memory, mem_size=2592 off=2592 size=1 | 1 | alloc_uevent_skb |
| loading | invalid access to memory, mem_size=272 off=272 size=8 | 1 | rb_free |
| loading | invalid access to memory, mem_size=28 off=28 size=4 | 1 | __secure_computing |
| loading | invalid access to memory, mem_size=288 off=288 size=4 | 1 | array_map_mem_usage |
| loading | invalid access to memory, mem_size=288 off=304 size=4 | 1 | stack_map_mem_usage |
| loading | invalid access to memory, mem_size=288 off=312 size=8 | 1 | sock_map_link |
| loading | invalid access to memory, mem_size=288 off=324 size=4 | 1 | dev_map_mem_usage |
| loading | invalid access to memory, mem_size=288 off=352 size=4 | 1 | operations_memory |
| loading | invalid access to memory, mem_size=288 off=392 size=8 | 1 | trie_mem_usage |
| loading | invalid access to memory, mem_size=288 off=452 size=4 | 1 | bpf_map_copy_value |
| loading | invalid access to memory, mem_size=288 off=824 size=4 | 1 | htab_map_mem_usage |
| loading | invalid access to memory, mem_size=304 off=304 size=1 | 1 | pnp_fixup_device |
| loading | invalid access to memory, mem_size=312 off=312 size=8 | 1 | invoke_bpf |
| loading | invalid access to memory, mem_size=3136 off=3332 size=4 | 1 | univ8250_console_match |
| loading | invalid access to memory, mem_size=3136 off=3432 size=4 | 1 | serial8250_register_ports |
| loading | invalid access to memory, mem_size=3136 off=3480 size=8 | 1 | serial8250_remove |
| loading | invalid access to memory, mem_size=32 off=200 size=8 | 1 | mnt_may_suid |
| loading | invalid access to memory, mem_size=32 off=32 size=4 | 1 | copy_map_value |
| loading | invalid access to memory, mem_size=320 off=376 size=8 | 1 | sysvipc_sem_proc_show |
| loading | invalid access to memory, mem_size=336 off=336 size=1 | 1 | identify_cpu |
| loading | invalid access to memory, mem_size=352 off=352 size=1 | 1 | ethtool_str_to_medium |
| loading | invalid access to memory, mem_size=36 off=36 size=1 | 1 | acpi_ut_verify_checksum |
| loading | invalid access to memory, mem_size=3928 off=3928 size=4 | 1 | kswapd |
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
| loading | invalid access to memory, mem_size=536 off=-16 size=8 | 1 | ovl_inode_version_get |
| loading | invalid access to memory, mem_size=536 off=-224 size=4 | 1 | ext4_get_branch |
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
| loading | invalid access to memory, mem_size=728 off=1136 size=8 | 1 | tcp_tso_segs |
| loading | invalid access to memory, mem_size=728 off=1336 size=4 | 1 | tcp_get_info |
| loading | invalid access to memory, mem_size=728 off=1368 size=4 | 1 | tcp_current_mss |
| loading | invalid access to memory, mem_size=728 off=1390 size=1 | 1 | tcp_openreq_init_rwin |
| loading | invalid access to memory, mem_size=728 off=2196 size=4 | 1 | tcp_set_keepalive |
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
| loading | invalid access to memory, mem_size=80 off=252 size=4 | 1 | setup_xstate_cache |
| loading | invalid access to memory, mem_size=80 off=80 size=4 | 1 | irq_create_of_mapping |
| loading | invalid access to memory, mem_size=8192 off=8196 size=1 | 1 | find_isa_irq_pin |
| loading | invalid access to memory, mem_size=8224 off=8224 size=1 | 1 | acpi_pnp_match |
| loading | invalid access to memory, mem_size=848 off=-8 size=4 | 1 | m_show |
| loading | invalid access to memory, mem_size=88 off=88 size=8 | 1 | show_map |
| loading | invalid access to memory, mem_size=9 off=16 size=8 | 1 | acpi_get_parent |
| loading | invalid access to memory, mem_size=9 off=32 size=8 | 1 | acpi_get_next_object |
| loading | invalid access to memory, mem_size=94 off=112 size=8 | 1 | vring_interrupt |
| loading | invalid access to memory, mem_size=96 off=96 size=1 | 1 | bpf_prog_kop_requirements |
| loading | invalid access to memory, mem_size=96 off=96 size=8 | 1 | bpf_prog_calc_tag |
| loading | invalid access to memory, mem_size=96 off=992 size=8 | 1 | bpf_prog_mark_insn_arrays_ready |
| loading | invalid func unknown#1144 | 1 | amd_get_event_constraints_f15h |
| loading | invalid func unknown#1168 | 1 | __pi___startup_64 |
| loading | invalid func unknown#1232 | 1 | __x64_sys_io_setup |
| loading | invalid func unknown#1248 | 1 | memremap |
| loading | invalid func unknown#1320 | 1 | ret_from_fork |
| loading | invalid func unknown#1512 | 1 | crash_nmi_callback |
| loading | invalid func unknown#1680 | 1 | bad_area_access_error |
| loading | invalid func unknown#1760 | 1 | do_syscall_64 |
| loading | invalid func unknown#2136 | 1 | blk_mq_end_request_batch |
| loading | invalid func unknown#2312 | 1 | tcp_zerocopy_receive |
| loading | invalid func unknown#2336 | 1 | mem_cgroup_css_online |
| loading | invalid func unknown#2392 | 1 | exc_page_fault |
| loading | invalid func unknown#2928 | 1 | x64_setup_rt_frame |
| loading | invalid func unknown#2976 | 1 | elf_load |
| loading | invalid func unknown#3168 | 1 | exc_device_not_available |
| loading | invalid func unknown#3264 | 1 | generic_map_delete_batch |
| loading | invalid func unknown#3432 | 1 | __x64_sys_capget |
| loading | invalid func unknown#3440 | 1 | netlink_getsockopt |
| loading | invalid func unknown#3736 | 1 | generic_map_update_batch |
| loading | invalid func unknown#4056 | 1 | exit_robust_list |
| loading | invalid func unknown#4192 | 1 | copy_fid_info_to_user |
| loading | invalid func unknown#4288 | 1 | genl_register_family |
| loading | invalid func unknown#4312 | 1 | __x64_sys_sched_getattr |
| loading | invalid func unknown#5208 | 1 | ptrace_request |
| loading | invalid func unknown#5264 | 1 | fanotify_read |
| loading | invalid func unknown#5392 | 1 | perf_read |
| loading | invalid func unknown#584 | 1 | __pi_startup_64_setup_gdt_idt |
| loading | invalid func unknown#600 | 1 | cpu_map_kthread_run |
| loading | invalid func unknown#616 | 1 | __x64_sys_io_cancel |
| loading | invalid func unknown#6432 | 1 | task_non_contending |
| loading | invalid func unknown#6464 | 1 | ethtool_rxnfc_copy_to_user |
| loading | invalid func unknown#6784 | 1 | madvise_vma_behavior |
| loading | invalid func unknown#9088 | 1 | blkdev_ioctl |
| loading | invalid read from stack R2 off=0 size=4 | 1 | btf_parse_fields |
| loading | invalid read from stack R2 off=120 size=4 | 1 | propagate_umount |
| loading | invalid read from stack R4 off=0 size=8 | 1 | inet_getpeer |
| loading | invalid read from stack R6 off=0 size=8 | 1 | truncate_inode_pages_range |
| loading | invalid read from stack R6 off=72 size=8 | 1 | bus_sort_breadthfirst |
| loading | invalid read from stack R9 off=8 size=1 | 1 | print_reg_state |
| loading | invalid read from stack R9 off=8 size=4 | 1 | init_memory_mapping |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffff8) off=0 size=8 | 1 | acpi_ds_create_operands |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffffe) off=0 size=2 | 1 | zlib_inflate_table |
| loading | invalid write to stack R0 off=0 size=4 | 1 | irq_domain_xlate_twocell |
| loading | invalid write to stack R12 off=0 size=1 | 1 | dev_map_hash_update_elem |
| loading | invalid write to stack R2 off=0 size=1 | 1 | hvc_console_print |
| loading | invalid write to stack R4 off=0 size=1 | 1 | sock_sendmsg |
| loading | invalid write to stack R4 off=0 size=8 | 1 | netdev_has_upper_dev_all_rcu |
| loading | invalid write to stack R5 off=0 size=1 | 1 | cpu_map_update_elem |
| loading | invalid write to stack R5 off=7 size=1 | 1 | netdev_nl_page_pool_get_doit |
| loading | invalid write to stack R6 off=0 size=4 | 1 | irq_domain_xlate_twothreecell |
| loading | math between mem_or_null pointer and 2147483648 is not allowed | 1 | pgd_free |
| loading | math between mem_or_null pointer and 2305843009213693951 is not allowed | 1 | rcu_barrier_handler |
| loading | math between percpu_mem pointer and -2109386752 is not allowed | 1 | free_percpu |
| loading | math between ptr_ pointer and 7046029254386353131 is not allowed | 1 | __free_event |
| loading | math between ptr_ pointer and 8224014511697361600 is not allowed | 1 | tasklet_action_common |
| loading | math between ptr_or_null_ pointer and -549755813764 is not allowed | 1 | __rmqueue_pcplist |
| loading | math between rcu_ptr_or_null_ pointer and 7046029254386353131 is not allowed | 1 | bpf_selem_unlink_nofail |
| loading | math between rdonly_mem pointer and 2147483648 is not allowed | 1 | early_ioremap_init |
| loading | math between rdonly_mem pointer and 7046029254386353131 is not allowed | 1 | kernfs_fop_release |
| loading | math between trusted_ptr_ pointer and 2147483648 is not allowed | 1 | arch_setup_zero_pages |
| loading | mem pointer offset -4294967295 is not allowed | 1 | bio_free |
| loading | misaligned access off (0x0; 0x7fffffff)+0 size 4 | 1 | __bpf_obj_drop_impl |
| loading | negative offset trusted_ptr_ ptr R1 off=-16 disallowed | 1 | __perf_remove_from_context |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_destroy | 1 | kmem_cache_iter_seq_stop |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_next | 1 | kmem_cache_iter_seq_next |
| loading | ptr_ pointer offset -4294967295 is not allowed | 1 | bpf_rb_root_free |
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
| loading | same insn cannot be used with different pointers (fp vs untrusted_ptr_) | 1 | blk_mq_alloc_queue |
| loading | same insn cannot be used with different pointers (mem vs ptr_) | 1 | __build_all_zonelists |
| loading | same insn cannot be used with different pointers (ptr_ vs ptr_or_null_) | 1 | amd_pmu_cpu_starting |
| loading | same insn cannot be used with different pointers (ptr_ vs rcu_ptr_) | 1 | profile_transition |
| loading | same insn cannot be used with different pointers (ptr_or_null_ vs ptr_) | 1 | do_mpage_readpage |
| loading | same insn cannot be used with different pointers (rdonly_mem vs ptr_) | 1 | dev_add_pack |
| loading | same insn cannot be used with different pointers (rdonly_untrusted_mem vs ptr_) | 1 | ep_insert |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs mem) | 1 | __netdev_upper_dev_unlink |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs rdonly_trusted_ptr_) | 1 | pci_setup |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs rdonly_trusted_ptr_) | 1 | acpi_remove_sci_handler |
| loading | same insn cannot be used with different pointers (untrusted_ptr_or_null_ vs untrusted_ptr_) | 1 | posix_cpu_timer_set |
| loading | sleepable global function __sys_bpf() called in non-sleepable prog | 1 | bpf_sys_bpf |
| loading | sleepable global function copy_clone_args_from_user() called in non-sleepable prog | 1 | __x64_sys_clone3 |
| loading | sleepable global function copy_from_bpfptr.11045() called in non-sleepable prog | 1 | bpf_iter_link_attach |
| loading | sleepable global function do_seccomp() called in non-sleepable prog | 1 | prctl_set_seccomp |
| loading | sleepable global function do_semtimedop() called in non-sleepable prog | 1 | __x64_sys_semop |
| loading | sleepable global function file_ioctl() called in non-sleepable prog | 1 | __x64_sys_ioctl |
| loading | sleepable global function ioctl_preallocate() called in non-sleepable prog | 1 | file_ioctl |
| loading | sleepable global function perf_copy_attr() called in non-sleepable prog | 1 | __x64_sys_perf_event_open |
| loading | sleepable global function wants_mount_setattr() called in non-sleepable prog | 1 | __x64_sys_mount_setattr |
| loading | trusted_ptr_ pointer offset -4294967295 is not allowed | 1 | bpf_list_head_free |
| loading | value -103079215104 makes ptr_or_null_ pointer be out of bounds | 1 | drop_links |
| loading | value -103079215104 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | ext4_ext_rm_idx |
| loading | value -120259084288 makes trusted_ptr_ pointer be out of bounds | 1 | dev_fill_forward_path |
| loading | value -12884901888 makes trusted_ptr_ pointer be out of bounds | 1 | __collect_linked_regs |
| loading | value -137438953472 makes mem pointer be out of bounds | 1 | _pci_assign_resource |
| loading | value -137438953472 makes rdonly_mem pointer be out of bounds | 1 | trace_adjust_address |
| loading | value -154618822656 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | module_get_offset_and_type |
| loading | value -17179869184 makes fp pointer be out of bounds | 1 | zerocopy_fill_skb_from_iter |
| loading | value -17179869184 makes percpu_ptr_or_null_ pointer be out of bounds | 1 | tcp_oow_rate_limited |
| loading | value -17179869184 makes rcu_ptr_ pointer be out of bounds | 1 | xps_queue_show |
| loading | value -17592186044416 makes ptr_ pointer be out of bounds | 1 | __ftrace_trace_stack |
| loading | value -257698037760 makes trusted_ptr_ pointer be out of bounds | 1 | audit_alloc_name |
| loading | value -2662879723520 makes ptr_or_null_ pointer be out of bounds | 1 | virtnet_disable_queue_pair |
| loading | value -3298534883328 makes percpu_ptr_ pointer be out of bounds | 1 | bpf_try_get_buffers |
| loading | value -34359738368 makes mem pointer be out of bounds | 1 | vmemmap_populate_compound_pages |
| loading | value -34359738368 makes rcu_ptr_or_null_ pointer be out of bounds | 1 | css_task_iter_start |
| loading | value -34359738368 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | __move_freepages_block |
| loading | value -360777252864 makes percpu_ptr_ pointer be out of bounds | 1 | bpf_event_output |
| loading | value -412316860320 makes ptr_or_null_ pointer be out of bounds | 1 | net_rx_queue_update_kobjects |
| loading | value -412316860416 makes ptr_or_null_ pointer be out of bounds | 1 | netdev_queue_update_kobjects |
| loading | value -4294967295 makes mem_or_null pointer be out of bounds | 1 | vring_new_virtqueue |
| loading | value -4294967296 makes fp pointer be out of bounds | 1 | intel_pmu_drain_pebs_nhm |
| loading | value -51539607536 makes ptr_or_null_ pointer be out of bounds | 1 | memblock_setclr_flag |
| loading | value -51539607552 makes mem pointer be out of bounds | 1 | setup_arch_pebs_sample_data |
| loading | value -51539607552 makes ptr_ pointer be out of bounds | 1 | intel_guest_get_msrs |
| loading | value -549755813888 makes ptr_ pointer be out of bounds | 1 | bpf_perf_event_output |
| loading | value -68719476736 makes rdonly_mem pointer be out of bounds | 1 | reserve_mem |
| loading | value -8589934592 makes fp pointer be out of bounds | 1 | intel_pmu_lbr_save_brstack |
| loading | value -8589934592 makes rcu_ptr_or_null_ pointer be out of bounds | 1 | kill_css_sync |
| loading | value -85899345920 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | mem_cgroup_update_lru_size |
| loading | value 4294967292 makes rdonly_mem pointer be out of bounds | 1 | acpi_ps_get_next_package_length |
| loading | variable percpu_ptr_ access var_off=(0x0; 0x3fffffffc) disallowed | 1 | handle_softirqs |
| loading | variable percpu_ptr_ access var_off=(0x0; 0x7fffffff8) disallowed | 1 | do_try_to_free_pages |
| loading | variable percpu_ptr_or_null_ access var_off=(0x0; 0xff8) disallowed | 1 | count_memcg_events |
| loading | variable percpu_ptr_or_null_ access var_off=(0x20; 0x18) disallowed | 1 | ip_rcv_core |
| loading | variable percpu_ptr_or_null_ access var_off=(0x20; 0x8) disallowed | 1 | blk_account_io_completion |
| loading | variable percpu_ptr_or_null_ access var_off=(0x40; 0x8) disallowed | 1 | __blk_mq_end_request_acct |
| loading | variable percpu_ptr_or_null_ access var_off=(0x60; 0x8) disallowed | 1 | blk_account_io_merge_request |
| loading | variable percpu_ptr_or_null_ access var_off=(0x6; 0x1) disallowed | 1 | inc_node_page_state |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| — | None recorded at this stage | — | — |

Result: verified.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.
