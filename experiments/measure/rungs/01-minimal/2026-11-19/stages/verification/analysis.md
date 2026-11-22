# Kernel measurement

Path: build. Stage: verification.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `unrecorded`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

| Measure | Definitions |
|---|---:|
| definitions | 22217 |
| compiled | 22217 |
| running_ebpf_from_boot | unknown |
| verified | 15540 |
| live_replaceable | unknown |
| native | unknown |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Live transaction: aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the per-view kernel rule publishes through a cgroup (image-link --cgroup), so this image has no aot live arm; number 5 keeps the runtime path's answer, and the aot path's number stays unknown for this configuration, not zero.

Live transaction: number 5 comes from the runtime path: the aot live arm did not run on this image.

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 1814 | 123 | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | page_fault_oops; perf_trace_task_prctl_unknown; perf_trace_cpuhp_exit |
| memory_bounds | 859 | 295 | invalid access to memory, mem_size=1 off=1 size=1 | set_memory_x; set_memory_uc; set_memory_p |
| offset_bounds | 795 | 272 | value -17179869184 makes rdonly_mem pointer be out of bounds | phys_pud_init; add_sysfs_param; dec_ucount |
| other | 740 | 95 | program of this type cannot use helper bpf_unspec#0 | phys_p4d_init; kernel_ident_mapping_free; flush_tlb_multi |
| program_context | 213 | 33 | program must be sleepable to call sleepable kfunc _copy_from_user | __x64_sys_rt_sigtimedwait; btf_get_info_by_fd; post_copy_siginfo_from_user |
| call_structure | 105 | 75 | recursive call from __btf_int_word_field() to __btf_int_word_field() | native_scalar_record_arg; check_ptr_to_btf_access; process_kf_arg_ptr_to_btf_id |
| ownership | 79 | 3 | R1 must be referenced or trusted | do_syslog; prb_read_valid; lru_activate |
| btf_prototype | 55 | 17 | arg#0 has unsupported set of tags | bpf_list_push_front_impl; bpf_copy_from_user_dynptr; bpf_dynptr_memset |
| stack | 52 | 23 | cannot spill pointers to stack into stack frame of the caller | __arg_track_join; proc_task_name; intel_pmu_drain_pebs_icl |
| pointer_member_access | 31 | 10 | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | srcu_barrier; trace_event_dyn_try_get_ref; alloc_fs_context |
| memory_alignment | 15 | 5 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 8 | __x64_sys_dup2; folio_lock_anon_vma_read; __x64_sys_getdents |
| loop_bound | 10 | 10 | infinite loop detected at insn 55 | tracing_wait_pipe; show_pwq; setup_boot_kprobe_events |
| scalar_argument | 4 | 1 | R2 is not a scalar | __apply_microcode_amd; __apply_microcode; perf_restore_debug_store |
| return_abi | 2 | 2 | Global function format_decode() return value not void or scalar. Only those are supported. | format_decode; next_tgid |
| memory_write_authority | 1 | 1 | R1 cannot write into rdonly_untrusted_mem | d_same_name |
| register_initialization | 1 | 1 | R2 !read_ok | hash_cands |

Recorded entries by tier: trusted 4776 unknown 1901 verified 15540.

Left out of the live transaction, by cause (the run's own record):

| Cause | Definitions |
|---|---:|
| retired_init_text | 1670 |
| aot_outside_core_text | 12 |
| runtime_hang | 6 |
| export_failed | 1 |

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | program of this type cannot use helper bpf_unspec#0 | 359 | __arch_hweight32; __arch_hweight64; __bio_queue_enter |
| loading | math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 208 | __irq_work_queue_local; __perf_event_read_cpu; __tasklet_hi_schedule |
| loading | invalid access to memory, mem_size=1 off=1 size=1 | 187 | __acpi_device_modalias; __add_preferred_console; __bpf_strncasecmp |
| loading | R1 invalid mem access 'untrusted_ptr_or_null_' | 142 | __add_disk; __blk_mq_end_request_acct; __bpf_async_init |
| loading | R1 invalid mem access 'scalar' | 94 | ___slab_alloc; __bpf_prog_select_runtime; __bpf_trampoline_unlink_prog |
| loading | program must be sleepable to call sleepable kfunc _copy_from_user | 87 | __copy_siginfo_from_user; __get_old_timespec32; __htab_map_lookup_and_delete_batch |
| loading | R3 invalid mem access 'mem_or_null' | 86 | __execmem_cache_free; alloc_htab_elem; arithmetic_emit |
| loading | invalid access to memory, mem_size=8 off=8 size=8 | 84 | __do_pipe_flags; __memcat_p; __platform_register_drivers |
| loading | R2 invalid mem access 'scalar' | 78 | __access_remote_vm; __btf_resolve_size; __btf_verifier_log_type |
| loading | R1 must be referenced or trusted | 76 | __console_rewind_all; __d_lookup_rcu; __folio_mark_dirty |
| loading | R7 invalid mem access 'scalar' | 65 | __bpf_prog_get; __pci_restore_msi_state; __perf_pmu_remove |
| loading | math between mem_or_null pointer and register with unbounded min value is not allowed | 65 | ___p4d_free_tlb; ___pmd_free_tlb; ___pud_free_tlb |
| loading | R0 invalid mem access 'scalar' | 62 | __do_jit; __kernfs_setattr; __rb_allocate_pages |
| loading | invalid func unknown#976 | 59 | __x64_sys_fstat; __x64_sys_fstatfs; __x64_sys_fstatfs64 |
| loading | invalid access to memory, mem_size=1 off=0 size=8 | 55 | ebpfos_kop_in16_emit_x86; ebpfos_kop_in32_emit_x86; ebpfos_kop_in8_emit_x86 |
| loading | R2 invalid mem access 'untrusted_ptr_or_null_' | 54 | __del_gendisk; __generic_remap_file_range_prep; __pci_enable_msix_range |
| loading | math between trusted_ptr_ pointer and register with unbounded min value is not allowed | 54 | __bio_release_pages; __iomap_read_end_io; __isolate_free_page |
| loading | R6 invalid mem access 'scalar' | 53 | __change_pid; __mark_inode_dirty; __memblock_reserve |
| loading | R3 invalid mem access 'scalar' | 49 | __sg_free_table; __unregister_kprobe_top; __x64_sys_fsconfig |
| loading | sleepable global function do_getname() called in non-sleepable prog | 43 | __getname_maybe_null; __x64_sys_chdir; __x64_sys_chroot |
| loading | value -17179869184 makes rdonly_mem pointer be out of bounds | 42 | active_load_balance_cpu_stop; arch_scale_cpu_capacity; arch_set_cpu_capacity |
| loading | math between mem pointer and register with unbounded min value is not allowed | 41 | __bpf_array_map_seq_show; __copy_xstate_to_uabi_buf; __gup_longterm_locked |
| loading | R8 invalid mem access 'scalar' | 40 | __bts_event_start; __traverse_mounts; __x64_sys_preadv |
| loading | R4 invalid mem access 'scalar' | 39 | __attach_to_pi_owner; __bitmap_shift_right; bpf_btf_find_by_name_kind |
| loading | invalid func unknown#1072 | 37 | __apply_to_page_range; __bpf_map_area_alloc; __get_user_pages |
| loading | R3 invalid mem access 'untrusted_ptr_or_null_' | 35 | __blk_mq_get_tag; __rb_reserve_next; __rhashtable_walk_find_next |
| loading | value -17179869184 makes percpu_ptr_ pointer be out of bounds | 31 | __bpf_local_storage_insert_cache; __bpf_ringbuf_reserve; __common_interrupt |
| loading | value -2147483648 makes mem pointer be out of bounds | 29 | __d_path; __sprint_symbol; acpi_dev_resource_interrupt |
| loading | value -2147483648 makes mem_or_null pointer be out of bounds | 29 | __set_print_fmt; anon_inodefs_dname; available_clocksource_show |
| loading | R1 type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_, percpu_ptr_or_null_, percpu_rcu_ptr_or_null_, percpu_trusted_ptr_or_null_, percpu_untrusted_ptr_or_null_, percpu_untrusted_mem, rdonly_percpu_untrusted_mem | 28 | alloc_file_pseudo; alloc_file_pseudo_noaccount; alloc_vfsmnt |
| loading | R9 invalid mem access 'scalar' | 28 | __rcu_free_sheaf_prepare; __simple_recursive_removal; __x64_sys_fsmount |
| loading | R2 unbounded memory access, make sure to bounds check any such access | 25 | __register_nmi_handler; __vmap_pages_range_noflush; alarm_forward_now |
| loading | R2 max value is outside of the allowed memory range | 24 | __initstub__kmod_cacheinfo__343_820_cache_ap_registerearly; __p4_pmu_enable_event; __pci_reset_function_locked |
| loading | R5 invalid mem access 'scalar' | 24 | __early_make_pgtable; __x64_sys_fcntl; bpf_get_current_comm |
| loading | math between trusted_ptr_ pointer and 7046029254386353131 is not allowed | 24 | __flush_work; __wait_on_freeing_inode; assign_work |
| loading | R0 invalid mem access 'untrusted_ptr_or_null_' | 23 | __tty_insert_flip_string_flags; __x64_sys_gethostname; acpi_ut_mutex_initialize |
| loading | R1 unbounded memory access, make sure to bounds check any such access | 22 | __pci_config_acs; alarm_try_to_cancel; alarmtimer_fired |
| loading | R5 invalid mem access 'untrusted_ptr_or_null_' | 22 | __ptrace_may_access; acpi_ns_remove_node; apply_wqattrs_commit |
| loading | value -2147483648 makes trusted_ptr_ pointer be out of bounds | 22 | __static_call_init; apply_alternatives; auxiliary_uevent |
| loading | R8 invalid mem access 'untrusted_ptr_or_null_' | 21 | __x64_sys_close_range; __x64_sys_getpriority; acpi_rs_match_vendor_resource |
| loading | invalid func unknown#2048 | 21 | __kfifo_to_user; __kfifo_to_user_r; __x64_sys_mincore |
| loading | value -154618822656 makes rdonly_mem pointer be out of bounds | 21 | __eoi_ioapic_pin; __ioapic_write_entry; alloc_ioapic_saved_registers |
| loading | R3 unbounded memory access, make sure to bounds check any such access | 20 | __acpi_get_override_irq; alarm_expires_remaining; bio_cpu_dead |
| loading | R4 invalid mem access 'mem_or_null' | 20 | __bpf_get_task_stack; __sha256_update; bitmap_parselist |
| loading | R7 invalid mem access 'untrusted_ptr_or_null_' | 20 | __list_lru_walk_one; __x64_sys_setpriority; blk_register_queue |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs trusted_ptr_) | 20 | __pci_read_msi_msg; __rt_mutex_start_proxy_lock; __set_oom_adj |
| loading | R1 type=scalar expected=fp | 19 | __import_iovec; __kernfs_iattrs; __kernfs_remove |
| loading | R4 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ffffff8) | 19 | cpu_show_common; cpu_show_gds; cpu_show_indirect_target_selection |
| loading | R1 invalid mem access 'trusted_ptr_or_null_' | 18 | __bpf_list_add; __vma_start_exclude_readers; acpi_ds_init_callbacks |
| loading | R6 invalid mem access 'trusted_ptr_or_null_' | 17 | __free_rcu; acpi_ns_check_return_value; bad_page |
| loading | arg#0 has unsupported set of tags | 17 | bpf_ebpfos_x86_buffer_fault_load16; bpf_ebpfos_x86_buffer_fault_load16_address_seed; bpf_ebpfos_x86_buffer_fault_load32 |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs untrusted_ptr_) | 17 | __x64_sys_get_robust_list; acpi_ns_install_node; acpi_ut_walk_package_tree |
| loading | R4 invalid mem access 'untrusted_ptr_or_null_' | 16 | __e820__mapped_all; __perf_event_set_bpf_prog; bpf_dup_insn_aux_data |
| loading | math between ptr_or_null_ pointer and register with unbounded min value is not allowed | 16 | ___d_drop; __d_lookup; __d_lookup_rcu_op_compare |
| loading | R1 invalid mem access 'ptr_or_null_' | 15 | __register_binfmt; balance_push_set; blk_mq_complete_request_remote |
| loading | R1 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 15 | adjust_ptr_min_max_vals; bpf_is_state_visited; check_kfunc_mem_size_reg |
| loading | R12 invalid mem access 'scalar' | 15 | __x64_sys_ioctl; acpi_ex_data_table_space_handler; apic_mem_wait_icr_idle |
| loading | R6 invalid mem access 'untrusted_ptr_or_null_' | 14 | aot_build_elf; bdev_release; blk_map_iter_next |
| loading | access beyond struct kref at off 0 size 8 | 14 | file_tty_write; tty_ioctl; tty_ldisc_deref |
| loading | invalid access to map value, value_size=7 off=7 size=1 | 14 | perf_trace_dma_alloc_class; perf_trace_dma_free_class; perf_trace_dma_map |
| loading | value -17179869184 makes trusted_ptr_ pointer be out of bounds | 14 | __zone_watermark_ok; blk_mq_alloc_tag_set; bpf_adj_branches |
| loading | R2 invalid mem access 'ptr_or_null_' | 13 | acpi_os_map_iomem; acpi_tb_set_table_loaded_flag; alloc_pebs_buffer |
| loading | arg#0 expected pointer to stack or const struct bpf_dynptr | 13 | __bpf_dynptr_data; __bpf_dynptr_data_rw; bpf_copy_from_user_dynptr |
| loading | recursive call from __btf_int_word_field() to __btf_int_word_field() | 13 | __btf_int_word_field; btf_int_word_field; check_helper_call |
| loading | R6 invalid mem access 'mem_or_null' | 12 | __kprobe_event_gen_cmd_start; acpi_ex_convert_to_buffer; acpi_ns_convert_to_resource |
| loading | R9 invalid mem access 'untrusted_ptr_or_null_' | 12 | __follow_mount_rcu; __sbitmap_queue_get_batch; __x64_sys_getcwd |
| loading | access beyond struct (anon) at off 0 size 8 | 12 | clear_tasks_mm_cpumask; dequeue_pushable_dl_task; dequeue_pushable_task |
| loading | cannot access ptr member next with moff 0 in struct list_head with off 0 size 4 | 12 | __free_event; alloc_fs_context; bio_free_folios |
| loading | invalid access to memory, mem_size=1 off=0 size=2 | 12 | ebpfos_kop_load32_emit_x86; ebpfos_kop_pushf64_emit_x86; ebpfos_kop_read_selector_cs_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=4 size=1 | 12 | acpi_ut_get_expected_return_types; ebpfos_kop_clflush_emit_x86; ebpfos_kop_current_task_emit_x86 |
| loading | R0 invalid mem access 'ptr_or_null_' | 11 | __update_idle_core; bts_update; dequeue_entities |
| loading | R1 32-bit pointer arithmetic prohibited | 11 | __mt_destroy; gup_fast_folio_allowed; ip4_addr_string |
| loading | R3 max value is outside of the allowed memory range | 11 | __sha256_final; bitmap_remap; bitmap_string |
| loading | invalid func unknown#2144 | 11 | __early_set_fixmap; __percpu_ref_switch_mode; __static_call_update_early |
| loading | same insn cannot be used with different pointers (trusted_ptr_or_null_ vs trusted_ptr_) | 11 | __intel_shared_reg_get_constraints; anon_vma_clone; bpf_iter_init_array_map |
| loading | same insn cannot be used with different pointers (untrusted_ptr_or_null_ vs trusted_ptr_) | 11 | __clocksource_register_scale; __ww_mutex_die; acpi_pci_root_create |
| loading | value -17179869184 makes ptr_ pointer be out of bounds | 11 | bpf_res_spin_unlock; bpf_res_spin_unlock_irqrestore; htab_unlock_bucket |
| loading | value -17179869184 makes rdonly_trusted_ptr_ pointer be out of bounds | 11 | __pci_set_power_state; create_kmalloc_caches; get_ldops |
| loading | invalid access to memory, mem_size=12 off=12 size=4 | 10 | bpf_core_composites_match; bpf_local_storage_map_check_btf; btf_decl_tag_log |
| loading | invalid func unknown#2832 | 10 | exc_alignment_check; exc_bounds; exc_coproc_segment_overrun |
| loading | math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed | 10 | bpf_cpumask_create; bpf_cpumask_release; exit_tasks_rcu_start |
| loading | program must be sleepable to call sleepable kfunc strncpy_from_user | 10 | __x64_sys_memfd_create; __x64_sys_prctl; bpf_copy_from_user_str |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs trusted_ptr_or_null_) | 10 | __btf_struct_show; __percpu_counter_init_many; acpi_pci_link_check_possible |
| loading | value -1374389534720 makes ptr_ pointer be out of bounds | 10 | print_other_cpu_stall; rcu_check_boost_fail; rcu_dump_cpu_stacks |
| loading | R2 pointer \|= pointer prohibited | 9 | __initstub__kmod_init__343_51_pci_arch_init3; __trace_trigger_soft_disabled; __x64_sys_reboot |
| loading | cannot spill pointers to stack into stack frame of the caller | 9 | bio_await; bio_submit_or_kill; blk_execute_rq |
| loading | dereference of modified percpu_ptr_or_null_ ptr R1 off=8 disallowed | 9 | device_pm_move_to_tail; eventfs_iterate; inherit_event |
| loading | invalid access to memory, mem_size=1 off=32 size=8 | 9 | buffer_fault_load16_emit; buffer_fault_load32_emit; buffer_fault_load64_emit |
| loading | invalid access to memory, mem_size=4 off=4 size=4 | 9 | __pci_size_bars; acpi_bus_init; acpi_osc_handshake |
| loading | invalid func unknown#440 | 9 | __bad_area_nosemaphore; bad_area_nosemaphore; current_save_fsgs |
| loading | recursive call from native_pointer_word() to native_pointer_word() | 9 | btf_check_subprog_call; btf_native_pointer_word; btf_native_record_entry_contract |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs untrusted_ptr_or_null_) | 9 | io_apic_init_mappings; iomap_iter; pcpu_init_md_blocks |
| loading | R3 32-bit pointer arithmetic prohibited | 8 | arch_prepare_optimized_kprobe; mas_find_child; mas_prev_node |
| loading | R3 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 8 | bpf_explored_state; check_native_callback_arg; check_return_code |
| loading | access beyond struct list_head at off 52 size 4 | 8 | anon_pipe_put_page; generic_pipe_buf_get; generic_pipe_buf_release |
| loading | access beyond struct refcount_struct at off 0 size 8 | 8 | __x64_sys_ptrace; alloc_pipe_info; bprm_execve |
| loading | sleepable global function __htab_map_lookup_and_delete_batch() called in non-sleepable prog | 8 | htab_lru_map_lookup_and_delete_batch; htab_lru_map_lookup_batch; htab_lru_percpu_map_lookup_and_delete_batch |
| loading | R0 invalid mem access 'mem_or_null' | 7 | acpi_table_show; ebpfos_kop_atomic32_emit_x86; execmem_fill_trapping_insns |
| loading | R0 unbounded memory access, make sure to bounds check any such access | 7 | blake2s_final; ntp_adjtimex; seq_put_decimal_ull_width |
| loading | R1 max value is outside of the allowed memory range | 7 | __bitmap_clear; __bitmap_set; acpi_ps_alloc_op |
| loading | R2 bitwise operator \|= on pointer prohibited | 7 | __mutex_lock; __mutex_lock_interruptible_slowpath; __mutex_lock_killable_slowpath |
| loading | R2 invalid mem access 'trusted_ptr_or_null_' | 7 | bpf_core_parse_spec; fs_lookup_param; radix_tree_next_chunk |
| loading | R2 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 7 | adjust_reg_min_max_vals; check_buffer_size_reg; check_ctx_access |
| loading | R3 invalid mem access 'trusted_ptr_or_null_' | 7 | __perf_tp_event_target_task; check_special_kfunc; event_pid_write |
| loading | R7 32-bit pointer arithmetic prohibited | 7 | __free_frozen_pages; __free_pages_ok; __free_pages_prepare |
| loading | R7 invalid mem access 'mem_or_null' | 7 | __kfifo_out; __kfifo_out_peek; copy_remote_vm_str |
| loading | R8 invalid mem access 'trusted_ptr_or_null_' | 7 | __d_move; __rb_erase_color; __rb_insert_augmented |
| loading | R8 unbounded memory access, make sure to bounds check any such access | 7 | base64_decode; copy_strings_kernel; dname_to_vma_addr |
| loading | invalid access to memory, mem_size=1 off=16 size=8 | 7 | ebpfos_kop_cpuid_emit_x86; movzx16rm8_emit; movzx32rm16_emit |
| loading | invalid access to memory, mem_size=1 off=2 size=1 | 7 | ebpfos_kop_frame_address0_emit_x86; ebpfos_kop_read_cr0_emit_x86; ebpfos_kop_read_cr2_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=6 size=1 | 7 | __trace_find_cmdline; ebpfos_kop_local_add64_emit_x86; ebpfos_kop_local_cmpxchg64_emit_x86 |
| loading | invalid access to memory, mem_size=72 off=72 size=8 | 7 | acpi_data_show; flush_bufs; free_buf |
| loading | invalid func unknown#880 | 7 | cpu_init; exc_int3; fpu__init_cpu |
| loading | invalid read from stack R2 off=0 size=1 | 7 | native_kop_nop_size; perf_event_comm; perf_event_ksymbol |
| loading | program must be sleepable to call sleepable kfunc check_zeroed_user | 7 | __x64_sys_file_setattr; __x64_sys_getxattrat; __x64_sys_listns |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 6 | intel_pmu_disable_event; p4_pmu_enable_event; perf_clear_dirty_counters |
| loading | R5 invalid mem access 'mem_or_null' | 6 | __hmac_sha256_preparekey; blake2s_update; bpf_jit_fill_hole_with_zero |
| loading | R7 unbounded memory access, make sure to bounds check any such access | 6 | alarm_start; early_serial_setup; native_call_arg_reg |
| loading | cannot access ptr member queuedata with moff 0 in struct request_queue with off 0 size 4 | 6 | __blk_mq_alloc_driver_tag; __blk_mq_free_request; __blk_mq_requeue_request |
| loading | invalid access to memory, mem_size=1 off=7 size=4 | 6 | percpu_area_regstore16_emit; percpu_area_regstore64_emit; percpu_area_regstore8_emit |
| loading | invalid access to memory, mem_size=9 off=9 size=1 | 6 | acpi_ev_install_handler; acpi_ev_reg_run; acpi_get_object_info |
| loading | invalid func unknown#1952 | 6 | exc_coprocessor_error; exc_simd_coprocessor_error; exc_spurious_interrupt_bug |
| loading | invalid size of register spill | 6 | devtmpfs_init; event_id_read; init_arch_pebs_on_cpu |
| loading | math between rdonly_mem pointer and register with unbounded min value is not allowed | 6 | idt_setup_apic_and_irq_gates; mp_irqdomain_alloc; pci_write_config |
| loading | same insn cannot be used with different pointers (fp vs untrusted_ptr_) | 6 | __down_common; barn_shrink; blk_mq_alloc_queue |
| loading | value -137438953472 makes trusted_ptr_or_null_ pointer be out of bounds | 6 | pci_assign_resource; pci_claim_resource; pci_reassign_resource |
| loading | R0 bitwise operator \|= on pointer prohibited | 5 | down_read; down_read_interruptible; down_read_killable |
| loading | R1 is ptr_hlist_node invalid negative access: off=-40 | 5 | console_resume_all; console_suspend_all; get_init_console_seq |
| loading | R1 must be a rcu pointer | 5 | bpf_task_from_pid; bpf_task_from_vpid; bpf_task_work_schedule |
| loading | R1 pointer arithmetic with <<= operator prohibited | 5 | bit_waitqueue; out_of_line_wait_on_bit; out_of_line_wait_on_bit_lock |
| loading | R12 invalid mem access 'mem_or_null' | 5 | bpf_obj_name_cpy; ebpfos_kop_atomic64_emit_x86; memcpy_and_pad |
| loading | R2 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 5 | collapse_large_pages; ioremap_page_range; lookup_pmd_address |
| loading | R2 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 5 | ring_buffer_alloc_read_page; ring_buffer_lock_reserve; ring_buffer_read_start |
| loading | R3 invalid mem access 'ptr_or_null_' | 5 | __initstub__kmod_binfmt_elf__455_2142_init_elf_binfmt1; __initstub__kmod_binfmt_script__305_156_init_script_binfmt1; bpf_get_raw_tracepoint |
| loading | R3 pointer arithmetic with >>= operator prohibited | 5 | __arch_prepare_bpf_trampoline; arch_bpf_trampoline_size; arch_prepare_bpf_call |
| loading | R4 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 5 | ring_buffer_empty_cpu; ring_buffer_map; ring_buffer_map_dup |
| loading | R4 unbounded memory access, make sure to bounds check any such access | 5 | __blk_mq_alloc_requests; blk_mq_sched_bio_merge; inactive_is_low |
| loading | R5 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 5 | check_map_access; check_resource_leak; check_stack_write |
| loading | R5 is ptr_btf_id_set8 invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 5 | buffer_context_filter; ebpfos_kprog_component_filter; rdmsr_context_filter |
| loading | R6 invalid mem access 'ptr_or_null_' | 5 | dyn_event_release; identify_secondary_cpu; kernel_read_file_from_path_initns |
| loading | invalid access to memory, mem_size=1 off=8 size=8 | 5 | __func_get_name; ntstore32_emit; ntstore64_emit |
| loading | invalid access to memory, mem_size=2 off=2 size=1 | 5 | __static_call_transform; acpi_ns_normalize_pathname; acpi_osi_setup |
| loading | math between mem_or_null pointer and 7046029254386353131 is not allowed | 5 | __var_waitqueue; alloc_ucounts; get_kprobe |
| loading | math between trusted_ptr_or_null_ pointer and 7046029254386353131 is not allowed | 5 | folio_wait_bit_common; folio_wake_bit; iomap_dio_complete |
| loading | math between trusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 5 | __free_one_page; folio_add_pin; gup_put_folio |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 8 | 5 | __fget_files; __fget_files_rcu; __x64_sys_dup2 |
| loading | same insn cannot be used with different pointers (fp vs trusted_ptr_) | 5 | __assign_resources_sorted; __blk_flush_plug; acpi_device_update_power |
| loading | value -1683627180032 makes rdonly_mem pointer be out of bounds | 5 | serial8250_get_port; serial8250_resume_port; serial8250_setup_port |
| loading | value -17179869184 makes mem pointer be out of bounds | 5 | btf_check_iter_arg; bts_buffer_setup_aux; pcpu_depopulate_chunk |
| loading | value -2302102470656 makes mem pointer be out of bounds | 5 | bpf_find_containing_subprog; bpf_subprog_returns_two_regs; btf_prepare_func_args |
| loading | value -34359738368 makes rdonly_mem pointer be out of bounds | 5 | cpu_init_replace_early_idt; idt_setup_early_pf; idt_setup_from_table |
| loading | value -8589934592 makes trusted_ptr_ pointer be out of bounds | 5 | amd_pmu_addr_offset; btf_field_iter_next; pcibios_lookup_irq |
| loading | value -85899345920 makes rdonly_mem pointer be out of bounds | 5 | __cpuhp_invoke_callback_range; __cpuhp_state_add_instance_cpuslocked; cpuhp_invoke_callback |
| loading | R0 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 4 | __check_mem_access; check_map_access_type; maybe_fork_scalars |
| loading | R1 is ptr_pglist_data invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 4 | __dec_node_state; __inc_node_state; __mod_node_page_state |
| loading | R1 is ptr_ucounts invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 4 | dec_rlimit_ucounts; do_dec_rlimit_put_ucounts; inc_rlimit_get_ucounts |
| loading | R1 is ptr_zone invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 4 | __dec_zone_state; __inc_zone_state; __mod_zone_page_state |
| loading | R12 32-bit pointer arithmetic prohibited | 4 | __ioread64_lo_hi; __ioread64be_hi_lo; __iowrite64_lo_hi |
| loading | R12 invalid mem access 'untrusted_ptr_or_null_' | 4 | acpi_hw_get_gpe_block_status; acpi_hw_get_gpe_status; bio_will_gap |
| loading | R2 32-bit pointer arithmetic prohibited | 4 | __genradix_free; __page_frag_cache_refill; emit_kop_desc_call |
| loading | R2 invalid mem access 'mem_or_null' | 4 | _get_random_bytes; acpi_parse_entries_array; genregs_get |
| loading | R2 is not a scalar | 4 | __apply_microcode; __apply_microcode_amd; perf_restore_debug_store |
| loading | R2 is ptr_bpf_map invalid variable offset: off=336, var_off=(0x0; 0x7fffffff8) | 4 | __fd_array_map_delete_elem; array_map_update_elem; bpf_fd_array_map_update_elem |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 4 | ring_buffer_map_get_reader; ring_buffer_read_page; ring_buffer_reset_cpu |
| loading | R5 invalid mem access 'ptr_or_null_' | 4 | intel_pmu_pebs_data_source_adl; intel_pmu_pebs_data_source_arl_h; intel_pmu_pebs_data_source_lnl |
| loading | R7 invalid mem access 'ptr_or_null_' | 4 | __detach_global_ctx_data; __x64_sys_ioprio_set; syscall_regfunc |
| loading | R7 invalid mem access 'trusted_ptr_or_null_' | 4 | bdi_set_strict_limit; bpf_async_update_prog_callback; get_signal |
| loading | R7 is ptr_hlist_node invalid negative access: off=-40 | 4 | __initstub__kmod_printk__534_4465_printk_late_init7; console_force_preferred_locked; printk_kthreads_shutdown |
| loading | R9 invalid mem access 'trusted_ptr_or_null_' | 4 | bpf_jit_subprogs; btf_repeat_fields; dentry_lru_isolate |
| loading | R9 max value is outside of the allowed memory range | 4 | kernel_ident_mapping_init; phys_pmd_init; phys_pte_init |
| loading | R9 unbounded memory access, make sure to bounds check any such access | 4 | ioapic_resume; percpu_counter_cpu_dead; populate_cand_cache |
| loading | access beyond struct spinlock at off 0 size 8 | 4 | __split_vma; __x64_sys_msync; copy_vma |
| loading | invalid access to memory, mem_size=1 off=0 size=15 | 4 | __copy_instruction; __recover_optprobed_insn; insn_fetch_from_user_inatomic |
| loading | invalid access to memory, mem_size=1 off=4 size=2 | 4 | ebpfos_kop_clflushopt_emit_x86; ebpfos_kop_cli_save_emit_x86; ebpfos_kop_clwb_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=40 size=8 | 4 | buffer_fault_load16_address_seed_emit; buffer_fault_load32_address_seed_emit; buffer_fault_load64_address_seed_emit |
| loading | invalid access to memory, mem_size=1 off=6 size=4 | 4 | percpu_area_regstore32_emit; percpu_area_xadd32_emit; percpu_regstore32_emit |
| loading | invalid access to memory, mem_size=256 off=264 size=1 | 4 | kprobe_perf_func; kprobe_trace_func; kretprobe_perf_func |
| loading | invalid access to memory, mem_size=8 off=16 size=4 | 4 | __bpf_get_stackid; alloc_uid; find_user |
| loading | invalid access to memory, mem_size=9216 off=9240 size=4 | 4 | acpi_ioapic_registered; mp_find_ioapic; mp_ioapic_registered |
| loading | invalid func unknown#1000 | 4 | __get_unmapped_area; __x64_sys_mremap; arch_get_unmapped_area_topdown |
| loading | invalid func unknown#1240 | 4 | __purge_vmap_area_lazy; _vm_unmap_aliases; drain_vmap_area_work |
| loading | invalid func unknown#3216 | 4 | change_protection; initialize_tlbstate_and_flush; mmap_action_complete |
| loading | invalid read from stack R1 off=0 size=1 | 4 | devt_from_devname; event_enable_read; proc_ns_readlink |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | 4 | __ns_ref_active_get; __ns_ref_active_put; bpf_spin_lock |
| loading | same insn cannot be used with different pointers (ptr_ vs trusted_ptr_) | 4 | __tracing_resize_ring_buffer; do_writepages; trace_set_ring_buffer_expanded |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs fp) | 4 | devres_release_all; devres_release_group; pcpu_balance_free |
| loading | same insn cannot be used with different pointers (untrusted_ptr_or_null_ vs ptr_or_null_) | 4 | __trace_remove_event_call; bpf_prog_pack_alloc; enqueue_dl_entity |
| loading | sleepable global function do_faccessat() called in non-sleepable prog | 4 | __x64_sys_access; __x64_sys_faccessat; __x64_sys_faccessat2 |
| loading | sleepable global function path_listxattrat() called in non-sleepable prog | 4 | __x64_sys_flistxattr; __x64_sys_listxattr; __x64_sys_listxattrat |
| loading | sleepable global function path_removexattrat() called in non-sleepable prog | 4 | __x64_sys_fremovexattr; __x64_sys_lremovexattr; __x64_sys_removexattr |
| loading | value -34359738368 makes percpu_ptr_or_null_ pointer be out of bounds | 4 | console_lock_spinning_disable_and_check; console_srcu_read_unlock; device_links_read_unlock |
| loading | value -51539607552 makes rdonly_mem pointer be out of bounds | 4 | apply_microcode_amd; collect_cpu_info_amd; microcode_bsp_resume |
| loading | R0 32-bit pointer arithmetic prohibited | 3 | pt_buffer_reset_offsets; push_data_sib; sx_hashfn |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=24, var_off=(0x0; 0x1fffffffe0) | 3 | acpi_ns_load_table; acpi_tb_delete_namespace_by_owner; acpi_tb_get_owner_id |
| loading | R1 is ptr_list_head invalid negative access: off=-15 | 3 | __kmem_cache_shrink; __kmem_cache_shutdown; refill_sheaf |
| loading | R12 invalid mem access 'trusted_ptr_or_null_' | 3 | memblock_add_range; wake_q_add; wake_q_add_safe |
| loading | R2 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 3 | __free_pages_core; free_reserved_page; has_managed_zone |
| loading | R2 type=scalar expected=fp | 3 | _copy_from_user; copy_from_user_nmi; copy_from_user_nofault |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x23000; 0xff8) | 3 | mlock_folio; mlock_new_folio; munlock_folio |
| loading | R3 is ptr_mmu_gather_batch invalid variable offset: off=16, var_off=(0x0; 0x7fffffff8) | 3 | __tlb_remove_folio_pages; __tlb_remove_folio_pages_size; __tlb_remove_page_size |
| loading | R3 is ptr_rb_node invalid negative access: off=-24 | 3 | __mod_tree_insert; mod_tree_insert; module_section_image_register |
| loading | R3 min value is negative, either use unsigned index or do a if (index >=0) check. | 3 | __show_mem; native_send_call_func_ipi; pidfs_remove_pid |
| loading | R4 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 3 | bpf_mark_chain_precision; find_prev_entry; mark_btf_func_reg_size |
| loading | R5 32-bit pointer arithmetic prohibited | 3 | __d_lookup_unhash; free_unref_folios; pollwake |
| loading | R6 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 3 | btf_struct_ids_match; btf_struct_store_access; btf_struct_walk |
| loading | R6 is ptr_hlist_node invalid negative access: off=-40 | 3 | __nbcon_atomic_flush_pending; nbcon_kthreads_wake; printk_kthreads_check_locked |
| loading | R6 is ptr_tk_fast invalid variable offset: off=8, var_off=(0x0; 0x38) | 3 | ktime_get_mono_fast_ns; ktime_get_raw_fast_ns; ktime_get_real_fast_ns |
| loading | R6 unbounded memory access, make sure to bounds check any such access | 3 | __smpboot_create_thread; param_array_get; parse_args |
| loading | R7 invalid mem access 'untrusted_btf_func_or_null' | 3 | queue_async_depth_show; queue_ra_show; queue_requests_show |
| loading | R7 is ptr_list_head invalid negative access: off=-8 | 3 | acpi_device_del_work_fn; kprobe_optimizer_thread; kthreadd |
| loading | R7 pointer += pointer prohibited | 3 | bd_prepare_to_claim; bpf_selem_link_map; bpf_selem_unlink_nofail |
| loading | R8 invalid mem access 'ptr_or_null_' | 3 | __do_SAK; sched_cpu_dying; show_state_filter |
| loading | R8 min value is negative, either use unsigned index or do a if (index >=0) check. | 3 | bitmap_cut; unit_free; univ8250_console_setup |
| loading | R9 is ptr_list_head invalid negative access: off=-8 | 3 | check_all_holdout_tasks; reclaim_pages; shrink_folio_list |
| loading | access beyond struct hlist_node at off 288 size 4 | 3 | find_inode; find_inode_fast; insert_inode_locked |
| loading | access beyond struct tty_port at off 364 size 4 | 3 | uart_carrier_raised; uart_dtr_rts; uart_free_xmit_buf |
| loading | arg#0 expected pointer to map value or allocated object | 3 | bpf_list_push_back_impl; bpf_list_push_front_impl; bpf_rbtree_add_impl |
| loading | arg#0 pointer type STRUCT perf_event must point to scalar, or struct with scalar | 3 | __pmu_ctx_sched_in; perf_mux_hrtimer_handler; visit_groups_merge |
| loading | arg#0 pointer type STRUCT xregs_state must point to scalar, or struct with scalar | 3 | intel_pmu_arch_lbr_read_xsave; intel_pmu_arch_lbr_xrstors; intel_pmu_arch_lbr_xsaves |
| loading | cannot access ptr member head with moff 0 in struct tty_bufhead with off 0 size 4 | 3 | serial_core_unregister_port; tty_buffer_flush; uart_startup |
| loading | cannot return stack pointer to the caller | 3 | range_string; resource_or_range; resource_string |
| loading | invalid access to memory, mem_size=1 off=-1 size=1 | 3 | earlycon_init; register_earlycon; repair_env_string |
| loading | invalid access to memory, mem_size=1 off=0 size=4 | 3 | disk_events_poll_msecs_show; ebpfos_kop_rdfsbase32_emit_x86; ebpfos_kop_return_address0_emit_x86 |
| loading | invalid access to memory, mem_size=16 off=16 size=8 | 3 | __perf_read_group_add; drop_collected_paths; tlb_flush_rmap_batch |
| loading | invalid access to memory, mem_size=24 off=48 size=8 | 3 | entity_lag; requeue_delayed_entity; reweight_task_fair |
| loading | invalid access to memory, mem_size=3 off=3 size=1 | 3 | ip4_addr_string_sa; ip6_addr_string_sa; rtc_str |
| loading | invalid access to memory, mem_size=32 off=32 size=8 | 3 | init_kprobes; property_entry_free_data; register_kretprobe |
| loading | invalid access to memory, mem_size=520 off=520 size=8 | 3 | bpf_mprog_pos_after; bpf_mprog_pos_before; bpf_mprog_pos_exact |
| loading | invalid access to memory, mem_size=64 off=64 size=8 | 3 | __rht_bucket_nested; nested_bucket_table_free; rht_bucket_nested_insert |
| loading | invalid access to memory, mem_size=8 off=8 size=4 | 3 | acpi_parse_ioapic; acpi_parse_sapic; groups_search |
| loading | invalid access to memory, mem_size=9216 off=9216 size=4 | 3 | clear_IO_APIC; enable_IO_APIC; setup_IO_APIC_irqs |
| loading | invalid access to memory, mem_size=9216 off=9224 size=8 | 3 | mask_ioapic_entries; restore_ioapic_entries; save_ioapic_entries |
| loading | invalid read from stack off -30+0 size 2 | 3 | __arg_track_join; arg_merge_offsets; fill_from_stack |
| loading | kernel function folio_mark_dirty args#0 expected pointer to STRUCT folio but R1 has a pointer to STRUCT list_head | 3 | filemap_page_mkwrite; iomap_page_mkwrite; unpin_user_page_range_dirty_lock |
| loading | math between percpu_mem_or_null pointer and register with unbounded min value is not allowed | 3 | pcpu_copy_value; pcpu_init_value; unregister_wide_hw_breakpoint |
| loading | math between trusted_ptr_ pointer and 8224014511697361600 is not allowed | 3 | ptrace_stop; task_clear_jobctl_pending; task_clear_jobctl_trapping |
| loading | misaligned access off (0x0; 0xfffffffffffffffc)+0 size 8 | 3 | __x64_sys_getdents; __x64_sys_getdents64; __x64_sys_old_readdir |
| loading | program must be sleepable to call sleepable kfunc strnlen_user | 3 | copy_strings; strndup_user; strnlen_user_nofault |
| loading | recursive call from __btf_scalar_region() to __btf_scalar_region() | 3 | __btf_scalar_region; btf_core_scalar_global; btf_type_is_scalar_region |
| loading | same insn cannot be used with different pointers (ptr_or_null_ vs trusted_ptr_) | 3 | acpi_disable_wakeup_device_power; device_del; sched_tick |
| loading | same insn cannot be used with different pointers (rdonly_mem vs trusted_ptr_) | 3 | bio_endio; early_acpi_process_madt; xas_create |
| loading | same insn cannot be used with different pointers (rdonly_trusted_ptr_ vs untrusted_ptr_) | 3 | __unregister_chrdev_region; acpi_ut_remove_address_range; acpi_ut_remove_interface |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs untrusted_ptr_or_null_) | 3 | acpi_wakeup_cpu; amd_pmu_cpu_starting; set_task_ioprio |
| loading | sleepable global function do_fchmodat() called in non-sleepable prog | 3 | __x64_sys_chmod; __x64_sys_fchmodat; __x64_sys_fchmodat2 |
| loading | sleepable global function path_getxattrat() called in non-sleepable prog | 3 | __x64_sys_fgetxattr; __x64_sys_getxattr; __x64_sys_lgetxattr |
| loading | sleepable global function path_setxattrat() called in non-sleepable prog | 3 | __x64_sys_fsetxattr; __x64_sys_lsetxattr; __x64_sys_setxattr |
| loading | value -137438953472 makes trusted_ptr_ pointer be out of bounds | 3 | ___free_pages; pci_bus_clip_resource; pci_do_resource_release_and_resize |
| loading | value -2147483648 makes fp pointer be out of bounds | 3 | acpi_sleep_init; pnp_add_device; symbol_string |
| loading | value -2147483648 makes rdonly_mem pointer be out of bounds | 3 | cmp_ex_sort; front_combine; try_adjacent_combine |
| loading | value -2302102470656 makes trusted_ptr_ pointer be out of bounds | 3 | bpf_check_cfg; call_instance; init_func_state |
| loading | value -360777252864 makes ptr_ pointer be out of bounds | 3 | bpf_get_stack_raw_tp; bpf_get_stackid_raw_tp; bpf_perf_event_output_raw_tp |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 2 | chip_data_update; free_moved_vector |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22c00; 0x3ff) | 2 | get_perf_callchain; put_callchain_entry |
| loading | R0 is ptr_task_struct invalid variable offset: off=1812, var_off=(0x0; 0xff) | 2 | perf_swevent_put_recursion_context; perf_trace_run_bpf_submit |
| loading | R0 pointer += pointer prohibited | 2 | inode_bit_waitqueue; vmap_node_shrink_count |
| loading | R1 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 2 | set_pte_vaddr; spurious_kernel_fault |
| loading | R1 is ptr_callback_head invalid negative access: off=-8 | 2 | __tlb_remove_table_one_rcu; bpf_task_work_callback |
| loading | R1 is ptr_irq_domain invalid variable offset: off=176, var_off=(0x0; 0x7fffffff8) | 2 | irq_domain_pop_irq; irq_domain_push_irq |
| loading | R1 is ptr_pglist_data invalid variable offset: off=96, var_off=(0x0; 0xfc0) | 2 | dec_zone_page_state; inc_zone_page_state |
| loading | R1 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 2 | pid_nr_ns; pid_vnr |
| loading | R1 is ptr_task_struct invalid variable offset: off=2138, var_off=(0x0; 0x7fff8) | 2 | x86_fsbase_read_task; x86_gsbase_read_task |
| loading | R1 min value is negative, either use unsigned index or do a if (index >=0) check. | 2 | tick_check_replacement; trace_options_core_read |
| loading | R1 must be a known constant | 2 | bpf_obj_new_impl; bpf_percpu_obj_new_impl |
| loading | R1 pointer += pointer prohibited | 2 | tasklet_action_common; update_event_fields |
| loading | R1 pointer arithmetic on btf_func prohibited | 2 | do_mmap; load_elf_binary |
| loading | R1 pointer arithmetic on btf_func_or_null prohibited | 2 | bpf_jit_free; print_cpu_stall |
| loading | R1 pointer arithmetic with >>= operator prohibited | 2 | d_alloc_parallel; set_intr_gate |
| loading | R12 max value is outside of the allowed memory range | 2 | acpi_ps_get_arg; uuid_string |
| loading | R2 is ptr_bpf_array invalid variable offset: off=336, var_off=(0x0; 0x7fffffff8) | 2 | bpf_percpu_array_copy; bpf_percpu_array_update |
| loading | R2 is ptr_hlist_node invalid negative access: off=-40 | 2 | __pr_flush; console_unblank |
| loading | R2 min value is negative, either use unsigned index or do a if (index >=0) check. | 2 | __reserve_bp_slot; apic_update_irq_cfg |
| loading | R2 pointer ^= pointer prohibited | 2 | __insert_inode_hash; inode_insert5 |
| loading | R2 tried to subtract pointer from scalar | 2 | sched_init_dl_servers; tsc_store_and_check_tsc_adjust |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | sched_balance_rq; smp_call_function_many_cond |
| loading | R3 is ptr_bpf_array invalid variable offset: off=336, var_off=(0x0; 0x7fffffff8) | 2 | percpu_array_map_lookup_elem; percpu_array_map_seq_show_elem |
| loading | R3 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 2 | bpf_add_kfunc_desc; check_subprogs |
| loading | R3 is ptr_bucket_table invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 2 | rhashtable_insert_slow; simple_xattrs_free |
| loading | R3 is ptr_cpudl invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | cpudl_clear; cpudl_set |
| loading | R3 is ptr_dma_block invalid variable offset: off=0, var_off=(0x0; 0xfffffff8) | 2 | dma_pool_alloc; dma_pool_free |
| loading | R3 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 2 | filemap_get_folios_dirty; find_lock_entries |
| loading | R3 is ptr_request_queue invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 2 | blk_queue_flag_clear; blk_queue_flag_set |
| loading | R3 is ptr_xa_node invalid variable offset: off=40, var_off=(0x0; 0x7f8) | 2 | __xas_next; __xas_prev |
| loading | R3 pointer += pointer prohibited | 2 | make_visible; resume_singlestep |
| loading | R3 pointer \|= pointer prohibited | 2 | __perf_event_task_sched_out; print_unknown_bootoptions |
| loading | R3 unbounded memory access, use 'var &= const' or 'if (var < const)' | 2 | bpf_probe_read_kernel; native_kop_uaccess_recovery |
| loading | R4 invalid mem access 'trusted_ptr_or_null_' | 2 | __pci_read_base; __queue_work |
| loading | R4 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 2 | filemap_get_folios_tag; find_get_entries |
| loading | R4 is ptr_x86_topology_system invalid variable offset: off=0, var_off=(0x0; 0x3fffffffc) | 2 | topology_get_logical_id; topology_unit_count |
| loading | R5 bitwise operator &= on pointer prohibited | 2 | arch_invalidate_pmem; clflush_cache_range |
| loading | R5 invalid mem access 'trusted_ptr_or_null_' | 2 | __dequeue_signal; arch_dup_task_struct |
| loading | R5 is ptr_rb_node invalid negative access: off=-16 | 2 | insert_vmap_area_augment; vmap_init_free_space |
| loading | R5 max value is outside of the allowed memory range | 2 | acpi_ps_get_depth_next; ident_pmd_init |
| loading | R5 unbounded memory access, make sure to bounds check any such access | 2 | check_stack_access_within_bounds; install_unbound_pwq |
| loading | R6 is ptr_device invalid negative access: off=-64 | 2 | pci_device_probe; pci_device_remove |
| loading | R6 is ptr_device invalid negative access: off=-8 | 2 | acpi_device_probe; acpi_device_remove |
| loading | R6 is ptr_sched_dl_entity invalid negative access: off=-392 | 2 | start_dl_timer; task_contending |
| loading | R6 pointer arithmetic with <<= operator prohibited | 2 | folio_copy; rb_alloc_aux |
| loading | R7 is ptr_inode invalid negative access: off=-56 | 2 | proc_map_files_instantiate; proc_pident_instantiate |
| loading | R7 is ptr_work_struct invalid negative access: off=-16 | 2 | bio_alloc_rescue; mmput_async_fn |
| loading | R7 min value is negative, either use unsigned index or do a if (index >=0) check. | 2 | bitmap_parse; unit_free_rcu |
| loading | R8 invalid mem access 'mem_or_null' | 2 | btf_verifier_log_member; stash_dentry |
| loading | R8 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 2 | __init_extra_mapping; vmemmap_pgd_populate |
| loading | R9 invalid mem access 'ptr_or_null_' | 2 | dyn_events_release_all; rcu_tasks_wait_gp |
| loading | access beyond struct fwnode_handle at off 1096 size 8 | 2 | acpi_bind_one; acpi_unbind_one |
| loading | access beyond struct kobject at off 64 size 8 | 2 | elv_attr_show; elv_attr_store |
| loading | access beyond struct list_head at off 16 size 4 | 2 | klist_next; klist_prev |
| loading | access beyond struct page at off 112 size 4 | 2 | folio_add_file_rmap_ptes; folio_remove_rmap_ptes |
| loading | access beyond struct raw_spinlock at off 0 size 8 | 2 | perf_event_exec; perf_event_exit_task_context |
| loading | access beyond the end of member state (mend:4) in struct module with off 0 size 8 | 2 | param_attr_show; param_attr_store |
| loading | arg#0 has pointer tag, but is not a pointer type | 2 | release_pages; rtc_tm_to_ktime |
| loading | arg#0 pointer type STRUCT fpstate must point to scalar, or struct with scalar | 2 | fpregs_lock_and_load; switch_fpu_return |
| loading | arg#0 reference type('STRUCT console') is ambiguous | 2 | nbcon_kthread_func; try_enable_preferred_console |
| loading | arg#1 pointer type STRUCT msi_msg must point to scalar, or struct with scalar | 2 | ioapic_configure_entry; msi_domain_set_affinity |
| loading | cannot access ptr member i_pipe with moff 0 in struct (anon) with off 0 size 4 | 2 | __d_add; d_add |
| loading | cannot access ptr member module with moff 0 in struct (anon) with off 0 size 4 | 2 | trace_event_dyn_put_ref; trace_event_dyn_try_get_ref |
| loading | cannot access ptr member node with moff 0 in struct srcu_usage with off 0 size 4 | 2 | srcu_barrier; srcu_barrier_one_cpu |
| loading | dereference of modified mem_or_null ptr R1 off=1 disallowed | 2 | bpf_strchrnul; bpf_strrchr |
| loading | invalid access to memory, mem_size=1 off=11 size=4 | 2 | percpu_area_store16_emit; percpu_store16_emit |
| loading | invalid access to memory, mem_size=1 off=12 size=4 | 2 | percpu_area_store32_emit; percpu_store32_emit |
| loading | invalid access to memory, mem_size=1 off=15 size=4 | 2 | percpu_area_store64_emit; percpu_store64_emit |
| loading | invalid access to memory, mem_size=1 off=3 size=4 | 2 | ebpfos_kop_percpu_area_read32_emit_x86; ebpfos_kop_percpu_read32_emit_x86 |
| loading | invalid access to memory, mem_size=1 off=9 size=4 | 2 | percpu_area_store8_emit; percpu_store8_emit |
| loading | invalid access to memory, mem_size=10 off=10 size=2 | 2 | arg_track_eq; verbose_arg_track |
| loading | invalid access to memory, mem_size=12 off=16 size=4 | 2 | btf_enum_show; btf_func_proto_log |
| loading | invalid access to memory, mem_size=2096 off=2096 size=8 | 2 | pfn_range_is_mapped; reserve_initrd |
| loading | invalid access to memory, mem_size=24 off=40 size=8 | 2 | update_protect_slice; wakeup_preempt_fair |
| loading | invalid access to memory, mem_size=2624 off=2640 size=4 | 2 | __e820__range_update; _e820__mapped_any |
| loading | invalid access to memory, mem_size=32 off=32 size=4 | 2 | compute_scc_callchain; copy_map_value |
| loading | invalid access to memory, mem_size=40 off=40 size=8 | 2 | iov_iter_alignment_iovec; iov_npages |
| loading | invalid access to memory, mem_size=512 off=-104 size=8 | 2 | shmem_inode_acct_blocks; shmem_inode_unacct_blocks |
| loading | invalid access to memory, mem_size=512 off=-72 size=8 | 2 | proc_fd_permission; proc_pid_permission |
| loading | invalid access to memory, mem_size=64 off=216 size=8 | 2 | virtqueue_map_page_attrs; virtqueue_unmap_page_attrs |
| loading | invalid access to memory, mem_size=64 off=248 size=8 | 2 | blk_mq_alloc_request_hctx; call_rcu_tasks |
| loading | invalid access to memory, mem_size=64 off=72 size=8 | 2 | pcpu_setup_first_chunk; setup_pebs_adaptive_sample_data |
| loading | invalid access to memory, mem_size=8 off=8 size=1 | 2 | acpi_cmos_rtc_space_handler; acpi_parse_x2apic_nmi |
| loading | invalid access to memory, mem_size=9216 off=9233 size=1 | 2 | IO_APIC_get_PCI_irq_vector; find_isa_irq_apic |
| loading | invalid access to memory, mem_size=96 off=96 size=1 | 2 | bpf_prog_kop_requirements; ebpfos_kop_native_argument6_emit_x86 |
| loading | invalid func unknown#1592 | 2 | handle_futex_death; ns_ioctl |
| loading | invalid func unknown#3120 | 2 | bpf_copy_to_user; bpf_iter_link_fill_link_info |
| loading | invalid read from stack R1 off=0 size=8 | 2 | __filemap_fdatawait_range; filemap_splice_read |
| loading | invalid read from stack R2 off=30 size=2 | 2 | intel_pmu_drain_arch_pebs; intel_pmu_drain_pebs_icl |
| loading | invalid read from stack R6 off=0 size=1 | 2 | console_setup; perf_event_text_poke_output |
| loading | kernel function save_fpregs_to_fpstate args#0 expected pointer to STRUCT fpu but R1 has a pointer to STRUCT task_struct | 2 | __switch_to; kernel_fpu_begin_mask |
| loading | math between ptr_or_null_ pointer and 7046029254386353131 is not allowed | 2 | __initstub__kmod_ucount__190_362_user_namespace_sysctl_init4; user_namespace_sysctl_init |
| loading | math between trusted_ptr_ pointer and 2147483648 is not allowed | 2 | arch_setup_zero_pages; shadow_lru_isolate |
| loading | math between trusted_ptr_or_null_ pointer and 8224014511697361600 is not allowed | 2 | tasklet_clear_sched; tasklet_unlock |
| loading | misaligned access off 0+39 size 4 | 2 | folio_get_anon_vma; folio_lock_anon_vma_read |
| loading | recursive call from __btf_same_scalar_layout() to __btf_same_scalar_layout() | 2 | __btf_same_scalar_layout; btf_same_scalar_layout |
| loading | recursive call from bpf_core_match_member() to bpf_core_match_member() | 2 | bpf_core_calc_relo_insn; bpf_core_match_member |
| loading | recursive call from btf_field_ranges() to btf_field_ranges() | 2 | btf_field_ranges; check_btf_field_ranges |
| loading | recursive call from cell_layout() to cell_layout() | 2 | cell_layout; process_kf_arg_ptr_to_btf_id |
| loading | recursive call from cell_layout.11849() to cell_layout.11849() | 2 | bpf_operations_update; cell_layout.11849 |
| loading | recursive call from eventfs_set_attrs() to eventfs_set_attrs() | 2 | eventfs_remount; eventfs_set_attrs |
| loading | recursive call from operations_fields() to operations_fields() | 2 | operations_alloc; operations_fields |
| loading | recursive call from parse_probe_arg() to parse_probe_arg() | 2 | parse_probe_arg; traceprobe_parse_probe_arg |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs fp) | 2 | __blk_mq_sched_dispatch_requests; dattrs_equal |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs ptr_) | 2 | intel_pmu_lbr_init_hsw; intel_pmu_lbr_init_skl |
| loading | same insn cannot be used with different pointers (untrusted_ptr_or_null_ vs untrusted_ptr_) | 2 | kernfs_link_sibling; try_to_free_pages |
| loading | sleepable global function __copy_siginfo_from_user() called in non-sleepable prog | 2 | __x64_sys_rt_sigqueueinfo; __x64_sys_rt_tgsigqueueinfo |
| loading | sleepable global function __get_old_timespec32() called in non-sleepable prog | 2 | get_old_itimerspec32; get_old_timespec32 |
| loading | sleepable global function copy_mnt_id_req() called in non-sleepable prog | 2 | __x64_sys_listmount; __x64_sys_statmount |
| loading | sleepable global function copy_uabi_to_xstate() called in non-sleepable prog | 2 | copy_sigframe_from_user_to_xstate; copy_uabi_from_kernel_to_xstate |
| loading | sleepable global function do_futimesat() called in non-sleepable prog | 2 | __x64_sys_futimesat; __x64_sys_utimes |
| loading | sleepable global function do_readlinkat() called in non-sleepable prog | 2 | __x64_sys_readlink; __x64_sys_readlinkat |
| loading | sleepable global function do_sched_setscheduler() called in non-sleepable prog | 2 | __x64_sys_sched_setparam; __x64_sys_sched_setscheduler |
| loading | sleepable global function do_sys_openat2() called in non-sleepable prog | 2 | __x64_sys_creat; do_sys_open |
| loading | sleepable global function do_sys_poll() called in non-sleepable prog | 2 | __x64_sys_poll; do_restart_poll |
| loading | sleepable global function futex2_setup_timeout() called in non-sleepable prog | 2 | __x64_sys_futex_wait; __x64_sys_futex_waitv |
| loading | sleepable global function kfifo_copy_from_user() called in non-sleepable prog | 2 | __kfifo_from_user; __kfifo_from_user_r |
| loading | sleepable global function simple_attr_write_xsigned() called in non-sleepable prog | 2 | simple_attr_write; simple_attr_write_signed |
| loading | sleepable global function vfs_open_tree() called in non-sleepable prog | 2 | __x64_sys_open_tree; __x64_sys_open_tree_attr |
| loading | value -2302102470656 makes trusted_ptr_or_null_ pointer be out of bounds | 2 | bpf_mark_subprog_exc_cb; sort_subprogs_topo |
| loading | value -34359738368 makes trusted_ptr_ pointer be out of bounds | 2 | free_frozen_page_commit; free_pcppages_bulk |
| loading | Global function bpf_trace_run12() with 13 > 5 args. Buggy compiler. | 1 | bpf_trace_run12 |
| loading | Global function format_decode() return value not void or scalar. Only those are supported. | 1 | format_decode |
| loading | Global function next_tgid() return value not void or scalar. Only those are supported. | 1 | next_tgid |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpus_share_smt |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22000; 0x1ff8) | 1 | folio_mark_accessed |
| loading | R0 is ptr___percpu_layout invalid variable offset: off=20482, var_off=(0x0; 0x78) | 1 | perf_arch_instruction_pointer |
| loading | R0 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0xff) | 1 | acpi_get_ioapic_id |
| loading | R0 is ptr_bio invalid negative access: off=-24 | 1 | iomap_add_to_ioend |
| loading | R0 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move |
| loading | R0 is ptr_list_head invalid variable offset: off=32, var_off=(0x0; 0x1ffffffffffffff8) | 1 | pnp_possible_config |
| loading | R0 is ptr_map_range invalid variable offset: off=23, var_off=(0x0; 0xffffffff8) | 1 | split_mem_range |
| loading | R0 is ptr_task_struct invalid variable offset: off=1812, var_off=(0x0; 0x7fffffff) | 1 | __perf_sw_event |
| loading | R0 is ptr_topo_scan invalid variable offset: off=36, var_off=(0x0; 0x3fffffffc) | 1 | topology_set_dom |
| loading | R0 pointer arithmetic on btf_func_or_null prohibited | 1 | bpf_jit_binary_pack_hdr |
| loading | R0 pointer \|= pointer prohibited | 1 | topa_alloc |
| loading | R1 bitwise operator &= on pointer prohibited | 1 | blk_rq_map_kern |
| loading | R1 cannot write into rdonly_untrusted_mem | 1 | d_same_name |
| loading | R1 invalid mem access 'mem_or_null' | 1 | bpf_task_work_cancel_and_free |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x17000; 0x7f8) | 1 | run_timer_softirq |
| loading | R1 is ptr___percpu_layout invalid variable offset: off=40, var_off=(0x24080; 0x718) | 1 | workqueue_softirq_action |
| loading | R1 is ptr_acpi_resource invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff) | 1 | acpi_rs_get_aml_length |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=0, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_install_table_with_override |
| loading | R1 is ptr_acpi_table_desc invalid variable offset: off=26, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_is_table_loaded |
| loading | R1 is ptr_acpi_table_madt invalid variable offset: off=0, var_off=(0x0; 0xff) | 1 | map_madt_entry |
| loading | R1 is ptr_bio invalid negative access: off=-24 | 1 | iomap_split_ioend |
| loading | R1 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_find_and_get_req |
| loading | R1 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4) | 1 | __bpf_lru_node_move_to_free |
| loading | R1 is ptr_bpf_map invalid variable offset: off=0, var_off=(0x0; 0x3fffffff) | 1 | bpf_struct_ops_map_update_elem |
| loading | R1 is ptr_bpf_map invalid variable offset: off=336, var_off=(0x0; 0xffffffff0) | 1 | insn_array_update_elem |
| loading | R1 is ptr_bpf_prog invalid variable offset: off=0, var_off=(0x7; 0x1ffffffff8) | 1 | bpf_remove_insns |
| loading | R1 is ptr_bpf_reg_state invalid variable offset: off=92, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_graph_node |
| loading | R1 is ptr_bpf_stack_map invalid variable offset: off=344, var_off=(0x0; 0x7fffffff8) | 1 | bpf_stackmap_extract |
| loading | R1 is ptr_callback_head invalid negative access: off=-296 | 1 | perf_pending_task |
| loading | R1 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 1 | iomap_write_begin |
| loading | R1 is ptr_hlist_node invalid negative access: off=-328 | 1 | blk_mq_hctx_notify_online |
| loading | R1 is ptr_hlist_node invalid negative access: off=-80 | 1 | show_cons_active |
| loading | R1 is ptr_hlist_nulls_node invalid variable offset: off=48, var_off=(0x0; 0xfffffff8) | 1 | htab_of_map_free |
| loading | R1 is ptr_inode invalid negative access: off=-16 | 1 | shmem_undo_range |
| loading | R1 is ptr_irq_work invalid negative access: off=-16 | 1 | bpf_mem_refill |
| loading | R1 is ptr_irq_work invalid negative access: off=-24 | 1 | bpf_task_work_irq |
| loading | R1 is ptr_irq_work invalid negative access: off=-8 | 1 | free_deferred_objects |
| loading | R1 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_lookup |
| loading | R1 is ptr_list_head invalid negative access: off=-1232 | 1 | task_seq_get_next |
| loading | R1 is ptr_list_head invalid negative access: off=-16 | 1 | fwnode_links_purge_suppliers |
| loading | R1 is ptr_list_head invalid negative access: off=-184 | 1 | tty_lookup_driver |
| loading | R1 is ptr_list_head invalid negative access: off=-36 | 1 | bpf_iter_kmem_cache_next |
| loading | R1 is ptr_list_head invalid negative access: off=-64 | 1 | clocksource_select_watchdog |
| loading | R1 is ptr_list_head invalid negative access: off=-7 | 1 | reclaim_clean_pages_from_list |
| loading | R1 is ptr_llist_node invalid negative access: off=-8 | 1 | rcu_sr_normal_gp_cleanup_work |
| loading | R1 is ptr_module_param_attrs invalid variable offset: off=112, var_off=(0x0; 0x3fffffffc0) | 1 | add_sysfs_param |
| loading | R1 is ptr_pid invalid variable offset: off=128, var_off=(0x0; 0xffffffff0) | 1 | propagate_has_child_subreaper |
| loading | R1 is ptr_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | x86_pmu_event_init |
| loading | R1 is ptr_sched_group invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | sched_balance_find_dst_cpu |
| loading | R1 is ptr_smp_text_poke_loc invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | smp_text_poke_int3_handler |
| loading | R1 is ptr_swevent_hlist invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | perf_swevent_add |
| loading | R1 is ptr_task_struct invalid variable offset: off=1216, var_off=(0x0; 0xffffffff0) | 1 | attach_pid |
| loading | R1 is ptr_timer_base invalid variable offset: off=112, var_off=(0x0; 0x7fffffff8) | 1 | enqueue_timer |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_consume |
| loading | R1 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_peek |
| loading | R1 is ptr_trace_buffer_desc invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | ring_buffer_desc |
| loading | R1 is ptr_work_struct invalid negative access: off=-384 | 1 | wb_workfn |
| loading | R1 is ptr_x86_hybrid_pmu invalid variable offset: off=336, var_off=(0x0; 0x1ffffff8) | 1 | intel_pmu_filter |
| loading | R1 is ptr_xa_node invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | node_tag_clear |
| loading | R1 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xfffffffffffffff8) | 1 | __radix_tree_delete |
| loading | R1 pointer ^= pointer prohibited | 1 | sysrq_sched_debug_show |
| loading | R1 pointer arithmetic on trusted_btf_func_or_null prohibited | 1 | do_one_initcall |
| loading | R1 pointer \|= pointer prohibited | 1 | vma_merge_new_range |
| loading | R12 invalid mem access 'ptr_or_null_' | 1 | smp_text_poke_batch_finish |
| loading | R12 is ptr_list_head invalid negative access: off=-24 | 1 | decay_va_pool_node |
| loading | R12 is ptr_rb_node invalid negative access: off=-16 | 1 | ns_tree_lookup_rcu |
| loading | R12 is ptr_rb_node invalid negative access: off=-568 | 1 | bpf_ksym_find |
| loading | R12 is ptr_task_struct invalid variable offset: off=808, var_off=(0x0; 0x1ffffff8) | 1 | cpudl_find |
| loading | R2 !read_ok | 1 | hash_cands |
| loading | R2 bitwise operator &= on pointer prohibited | 1 | copy_user_flushcache |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | find_later_rq |
| loading | R2 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | msi_set_affinity |
| loading | R2 is ptr_acpi_device invalid variable offset: off=256, var_off=(0x0; 0x60) | 1 | acpi_device_set_power |
| loading | R2 is ptr_backtrack_state invalid variable offset: off=12, var_off=(0x0; 0x3fc) | 1 | bpf_bt_sync_linked_regs |
| loading | R2 is ptr_bio invalid negative access: off=-24 | 1 | iomap_init_ioend |
| loading | R2 is ptr_bio invalid negative access: off=-48 | 1 | __blkdev_direct_IO |
| loading | R2 is ptr_blk_flush_queue invalid variable offset: off=24, var_off=(0x0; 0x10) | 1 | blk_flush_complete_seq |
| loading | R2 is ptr_blk_mq_tags invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | blk_mq_rq_ctx_init |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff8) | 1 | bpf_free_kfunc_btf_tab |
| loading | R2 is ptr_bpf_kfunc_btf_tab invalid variable offset: off=16, var_off=(0x0; 0xffffffff8) | 1 | find_kfunc_desc_btf |
| loading | R2 is ptr_bpf_local_storage invalid variable offset: off=0, var_off=(0x0; 0x7fff8) | 1 | bpf_selem_unlink_storage_nolock_misc |
| loading | R2 is ptr_bpf_map invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_push_elem |
| loading | R2 is ptr_bpf_native_abi invalid variable offset: off=36, var_off=(0x0; 0xff0) | 1 | bpf_native_abi_plan |
| loading | R2 is ptr_bpf_prog invalid variable offset: off=96, var_off=(0x0; 0x7fffffff8) | 1 | bpf_patch_insn_single |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | mark_btf_ld_reg |
| loading | R2 is ptr_bpf_reg_state invalid variable offset: off=88, var_off=(0x0; 0x7ffffffff8) | 1 | mark_reg_unknown |
| loading | R2 is ptr_bpf_stack_map invalid variable offset: off=344, var_off=(0x0; 0x7fffffff8) | 1 | stack_map_delete_elem |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=3310, var_off=(0x0; 0x7fffffffff0) | 1 | check_fastcall_stack_contract |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=64, var_off=(0x0; 0x3fffffffff0) | 1 | check_max_stack_depth |
| loading | R2 is ptr_bpf_verifier_env invalid variable offset: off=80, var_off=(0x0; 0x7fffffff8) | 1 | __add_used_map |
| loading | R2 is ptr_btf_type invalid variable offset: off=8, var_off=(0x0; 0x7fff8) | 1 | btf_distill_native_func_proto |
| loading | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | __set_cpus_allowed_ptr_locked |
| loading | R2 is ptr_folio_batch invalid variable offset: off=0, var_off=(0x0; 0x7f8) | 1 | filemap_get_folios_contig |
| loading | R2 is ptr_insn invalid variable offset: off=0, var_off=(0x0; 0x1ff) | 1 | insn_get_opcode |
| loading | R2 is ptr_irq_work invalid negative access: off=-16 | 1 | worker_for_call_rcu |
| loading | R2 is ptr_list_head invalid negative access: off=-36 | 1 | kmem_cache_iter_seq_start |
| loading | R2 is ptr_list_head invalid negative access: off=-88 | 1 | __clocksource_watchdog_kthread |
| loading | R2 is ptr_list_head invalid variable offset: off=-108, var_off=(0x0; 0x1fffffffc) | 1 | flush_workqueue_prep_pwqs |
| loading | R2 is ptr_maple_node invalid variable offset: off=8, var_off=(0x0; 0xff8) | 1 | cp_dst_to_slots |
| loading | R2 is ptr_mq_inflight invalid variable offset: off=8, var_off=(0x0; 0x4) | 1 | blk_mq_check_in_driver |
| loading | R2 is ptr_pci_dev invalid variable offset: off=1440, var_off=(0x0; 0x3fffffffc) | 1 | pci_restore_config_space_range |
| loading | R2 is ptr_pci_saved_state invalid variable offset: off=4, var_off=(0x0; 0x1ffffffff) | 1 | pci_load_saved_state |
| loading | R2 is ptr_pglist_data invalid variable offset: off=0, var_off=(0x0; 0x3ffffffffc0) | 1 | wakeup_kswapd |
| loading | R2 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | put_pid |
| loading | R2 is ptr_pid invalid variable offset: off=8, var_off=(0x0; 0x1ffffffff0) | 1 | free_pid |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0x3ff8) | 1 | x86_setup_perfctr |
| loading | R2 is ptr_pmu invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | lnl_latency_data |
| loading | R2 is ptr_pool_workqueue invalid variable offset: off=28, var_off=(0x0; 0x3c) | 1 | pwq_dec_nr_in_flight |
| loading | R2 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0xffffffff) | 1 | __hvc_poll |
| loading | R2 is ptr_work_struct invalid negative access: off=-8 | 1 | delayed_vfree_work |
| loading | R2 is ptr_work_struct invalid variable offset: off=0, var_off=(0xffffffffffffe000; 0x1ff8) | 1 | purge_vmap_node |
| loading | R2 must be referenced or trusted | 1 | group_sched_out |
| loading | R2 pointer arithmetic on btf_func prohibited | 1 | load_elf_interp |
| loading | R2 pointer arithmetic on btf_func_or_null prohibited | 1 | close_pipe_on_cpu |
| loading | R2 pointer arithmetic with >>= operator prohibited | 1 | slow_virt_to_phys |
| loading | R3 bitwise operator \|= on pointer prohibited | 1 | ww_mutex_trylock |
| loading | R3 invalid mem access 'rdonly_mem_or_null' | 1 | text_poke_early |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23800; 0x3ff) | 1 | get_random_u8 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23a00; 0x1fc) | 1 | get_random_u32 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23a00; 0xfe) | 1 | get_random_u16 |
| loading | R3 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x23b00; 0x78) | 1 | get_random_u64 |
| loading | R3 is ptr_bpf_bloom_filter invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | bloom_map_peek_elem |
| loading | R3 is ptr_bpf_mprog_entry invalid variable offset: off=0, var_off=(0x0; 0x1f8) | 1 | bpf_mprog_attach |
| loading | R3 is ptr_bpf_verifier_env invalid variable offset: off=8, var_off=(0x0; 0x7fffffffff0) | 1 | add_subprog_and_kfunc |
| loading | R3 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | btf_resolve |
| loading | R3 is ptr_cpumap invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | matrix_alloc_area |
| loading | R3 is ptr_cpupri invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | cpupri_set |
| loading | R3 is ptr_hlist_node invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | unuse_temporary_mm |
| loading | R3 is ptr_hrtimer_cpu_base invalid variable offset: off=0, var_off=(0x20; 0xc0) | 1 | __hrtimer_run_queues |
| loading | R3 is ptr_insn invalid variable offset: off=8, var_off=(0x0; 0xff) | 1 | insn_is_nop |
| loading | R3 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_unmap |
| loading | R3 is ptr_list_head invalid negative access: off=-232 | 1 | srcu_init |
| loading | R3 is ptr_list_head invalid variable offset: off=-136, var_off=(0x0; 0x1ffffff8) | 1 | pull_rt_task |
| loading | R3 is ptr_list_head invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | pcpu_balance_workfn |
| loading | R3 is ptr_maple_copy invalid variable offset: off=0, var_off=(0x0; 0x1ff8) | 1 | cp_is_new_root |
| loading | R3 is ptr_pci_dev invalid variable offset: off=24, var_off=(0x10; 0x7c0) | 1 | pci_ea_init |
| loading | R3 is ptr_perf_event invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | intel_pmu_late_setup |
| loading | R3 is ptr_perf_event invalid variable offset: off=376, var_off=(0x0; 0xffffff8) | 1 | intel_pmu_enable_event |
| loading | R3 is ptr_pglist_data invalid variable offset: off=128, var_off=(0x0; 0xfc0) | 1 | adjust_managed_page_count |
| loading | R3 is ptr_simple_xattr invalid variable offset: off=8, var_off=(0x0; 0xffffffffffffffff) | 1 | simple_xattr_add |
| loading | R3 is ptr_slab_sheaf invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | kmem_cache_alloc_from_sheaf_noprof |
| loading | R3 is ptr_task_struct invalid variable offset: off=808, var_off=(0x0; 0x1ffffff8) | 1 | migration_cpu_stop |
| loading | R3 is ptr_timer_base invalid variable offset: off=0, var_off=(0x0; 0xf8) | 1 | detach_if_pending |
| loading | R3 is ptr_trace_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffff8) | 1 | ring_buffer_poll_remote |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=0, var_off=(0x0; 0x3ffffffff) | 1 | tty_prepare_flip_string |
| loading | R3 is ptr_tty_buffer invalid variable offset: off=32, var_off=(0x0; 0x1ffffffff) | 1 | uart_insert_char |
| loading | R3 is ptr_watchdog_cpu_data invalid variable offset: off=0, var_off=(0x0; 0xffffffff8) | 1 | watchdog_check_skew |
| loading | R3 is ptr_writeback_control invalid variable offset: off=48, var_off=(0x0; 0x7f8) | 1 | writeback_iter |
| loading | R3 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_del_exclusive |
| loading | R3 is ptr_zone invalid variable offset: off=256, var_off=(0x0; 0x3ffffffff8) | 1 | try_to_claim_block |
| loading | R3 min value is negative, either use unsigned or 'var &= const' | 1 | btf_show_start_type |
| loading | R4 bitwise operator &= on pointer prohibited | 1 | arch_wb_cache_pmem |
| loading | R4 bitwise operator \|= on pointer prohibited | 1 | mutex_trylock |
| loading | R4 invalid mem access 'ptr_or_null_' | 1 | print_cpu_stall_info |
| loading | R4 invalid mem access 'rdonly_untrusted_mem_or_null' | 1 | bpf_d_path |
| loading | R4 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | __vunmap_range_noflush |
| loading | R4 is ptr___percpu_layout invalid variable offset: off=8, var_off=(0x25000; 0x7f8) | 1 | check_deadlock_ABBA |
| loading | R4 is ptr_bpf_insn_aux_data invalid variable offset: off=-153, var_off=(0x0; 0x1fffffffff8) | 1 | bpf_patch_insn_data |
| loading | R4 is ptr_btf_record invalid variable offset: off=0, var_off=(0x0; 0x1ffffffff0) | 1 | btf_record_find |
| loading | R4 is ptr_inode invalid negative access: off=-108 | 1 | memfd_add_seals |
| loading | R4 is ptr_kobj_map invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | kobj_map |
| loading | R4 is ptr_list_head invalid negative access: off=-31 | 1 | __pause_named_trigger |
| loading | R4 is ptr_lruvec invalid variable offset: off=0, var_off=(0x0; 0xffffffff0) | 1 | isolate_lru_folios |
| loading | R4 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | ptrace_event_pid |
| loading | R4 is ptr_pid invalid variable offset: off=48, var_off=(0x0; 0x7fffffff8) | 1 | get_pid_task |
| loading | R4 is ptr_zone invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | __rmqueue_pcplist |
| loading | R4 max value is outside of the allowed memory range | 1 | acpi_rs_get_resource_source |
| loading | R4 pointer += pointer prohibited | 1 | __lookup_mnt |
| loading | R4 pointer arithmetic with <<= operator prohibited | 1 | wake_up_bit |
| loading | R5 bitwise operator \|= on pointer prohibited | 1 | insert_work |
| loading | R5 invalid mem access 'btf_func_or_null' | 1 | bpf_operations_set_targets |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_get_kfunc_addr |
| loading | R5 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=340, var_off=(0x0; 0x7ffffffff8) | 1 | bpf_jit_find_kfunc_model |
| loading | R5 is ptr_bpf_verifier_log invalid variable offset: off=36, var_off=(0x0; 0x3ff) | 1 | bpf_verifier_vlog |
| loading | R5 is ptr_btf_type invalid variable offset: off=0, var_off=(0x0; 0xffffc) | 1 | btf_datasec_resolve |
| loading | R5 is ptr_btf_verifier_env invalid variable offset: off=24, var_off=(0x0; 0xffffffff0) | 1 | env_stack_push |
| loading | R5 is ptr_bts_buffer invalid variable offset: off=80, var_off=(0x0; 0x1fffffffe0) | 1 | bts_buffer_reset |
| loading | R5 is ptr_cea_exception_stacks invalid negative access: off=-16 | 1 | get_stack_info_noinstr |
| loading | R5 is ptr_cpuinfo_x86 invalid variable offset: off=48, var_off=(0x0; 0x1ff8) | 1 | x86_match_cpu |
| loading | R5 is ptr_folio_batch invalid variable offset: off=8, var_off=(0x0; 0x7f8) | 1 | filemap_get_read_batch |
| loading | R5 is ptr_list_head invalid negative access: off=-16 | 1 | plist_del |
| loading | R5 is ptr_lruvec invalid variable offset: off=0, var_off=(0x0; 0xfffffffffffffff8) | 1 | lruvec_lru_size |
| loading | R5 is ptr_pid invalid variable offset: off=136, var_off=(0x0; 0xffffffff0) | 1 | bpf_iter_attach_task |
| loading | R5 is ptr_trace_buffer invalid variable offset: off=16, var_off=(0x0; 0x1ffffff8) | 1 | ring_buffer_poll_wait |
| loading | R5 is ptr_trace_pid_list invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | trace_pid_list_clear |
| loading | R5 is ptr_ucounts invalid variable offset: off=56, var_off=(0x0; 0x7fffffff8) | 1 | dec_ucount |
| loading | R5 pointer += pointer prohibited | 1 | lookup_mountpoint |
| loading | R6 bitwise operator \|= on pointer prohibited | 1 | rwsem_down_read_slowpath |
| loading | R6 is ptr_acpi_table_desc invalid variable offset: off=16, var_off=(0x0; 0x1fffffffe0) | 1 | acpi_tb_parse_fadt |
| loading | R6 is ptr_bpf_mprog_bundle invalid variable offset: off=7, var_off=(0x0; 0x3f8) | 1 | bpf_mprog_detach |
| loading | R6 is ptr_callback_head invalid negative access: off=-16 | 1 | __free_by_rcu |
| loading | R6 is ptr_callback_head invalid negative access: off=-1920 | 1 | delayed_put_task_struct |
| loading | R6 is ptr_hlist_node invalid negative access: off=-80 | 1 | console_device |
| loading | R6 is ptr_hlist_node invalid variable offset: off=-56, var_off=(0x0; 0x1ffffff8) | 1 | trace_rb_cpu_prepare |
| loading | R6 is ptr_inode invalid negative access: off=-16 | 1 | proc_pid_make_base_inode |
| loading | R6 is ptr_inode invalid negative access: off=-32 | 1 | shmem_tmpfile |
| loading | R6 is ptr_inode invalid negative access: off=-40 | 1 | proc_evict_inode |
| loading | R6 is ptr_inode invalid negative access: off=-48 | 1 | proc_get_inode |
| loading | R6 is ptr_inode invalid negative access: off=-544 | 1 | bdev_fput |
| loading | R6 is ptr_inode invalid negative access: off=-72 | 1 | proc_pid_make_inode |
| loading | R6 is ptr_kobject invalid negative access: off=-160 | 1 | blk_mq_hw_sysfs_release |
| loading | R6 is ptr_kthread_work invalid negative access: off=-120 | 1 | pwq_release_workfn |
| loading | R6 is ptr_list_head invalid negative access: off=-256 | 1 | blk_mq_alloc_and_init_hctx |
| loading | R6 is ptr_list_head invalid negative access: off=-56 | 1 | device_links_flush_sync_list |
| loading | R6 is ptr_task_struct invalid variable offset: off=1216, var_off=(0x0; 0xffffffff0) | 1 | change_pid |
| loading | R6 is ptr_task_struct invalid variable offset: off=2192, var_off=(0x0; 0x7fffffff8) | 1 | ptrace_set_debugreg |
| loading | R6 is ptr_timer_list invalid negative access: off=-1952 | 1 | wake_oom_reaper |
| loading | R6 is ptr_tracepoint_func invalid negative access: off=-8 | 1 | tracepoint_probe_unregister |
| loading | R6 is ptr_vfsmount invalid negative access: off=-16 | 1 | init_mount_tree |
| loading | R6 is ptr_wake_q_node invalid negative access: off=-1600 | 1 | wake_up_q |
| loading | R6 is ptr_work_struct invalid negative access: off=-16 | 1 | blk_mq_requeue_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-32 | 1 | async_run_entry_fn |
| loading | R6 is ptr_work_struct invalid negative access: off=-4 | 1 | irq_affinity_notify |
| loading | R6 is ptr_work_struct invalid negative access: off=-416 | 1 | module_section_image_free_work |
| loading | R6 is ptr_work_struct invalid negative access: off=-56 | 1 | entry_release_work |
| loading | R6 is ptr_x86_pmu invalid variable offset: off=656, var_off=(0x0; 0x3fffffffc) | 1 | x86_add_exclusive |
| loading | R6 is ptr_xa_node invalid variable offset: off=552, var_off=(0x0; 0xfffffffffffffff8) | 1 | __radix_tree_replace |
| loading | R6 max value is outside of the allowed memory range | 1 | irq_affinity_setup |
| loading | R6 pointer += pointer prohibited | 1 | pfn_range_intersects_zones |
| loading | R6 pointer arithmetic with >>= operator prohibited | 1 | shmem_add_to_page_cache |
| loading | R7 invalid mem access 'btf_func_or_null' | 1 | blk_mq_alloc_sched_ctx_batch |
| loading | R7 invalid mem access 'rdonly_mem_or_null' | 1 | strlcat |
| loading | R7 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | populate_extra_pmd |
| loading | R7 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | intel_pmu_disable_event_ext |
| loading | R7 is ptr_bio invalid negative access: off=-36 | 1 | ioend_writeback_end_bio |
| loading | R7 is ptr_bpf_verifier_env invalid variable offset: off=4312, var_off=(0x0; 0x7fffffffff0) | 1 | grow_stack_state |
| loading | R7 is ptr_callback_head invalid negative access: off=-32 | 1 | percpu_ref_switch_to_atomic_rcu |
| loading | R7 is ptr_device invalid negative access: off=-11 | 1 | virtio_dev_remove |
| loading | R7 is ptr_device invalid negative access: off=-12 | 1 | pci_acpi_setup |
| loading | R7 is ptr_hlist_node invalid negative access: off=-20 | 1 | scan_positives |
| loading | R7 is ptr_hrtimer invalid negative access: off=-4 | 1 | dl_task_timer |
| loading | R7 is ptr_hrtimer invalid negative access: off=-84 | 1 | inactive_task_timer |
| loading | R7 is ptr_inode invalid negative access: off=-64 | 1 | proc_fdinfo_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-8 | 1 | proc_ns_instantiate |
| loading | R7 is ptr_inode invalid negative access: off=-80 | 1 | shmem_evict_inode |
| loading | R7 is ptr_inode invalid negative access: off=-96 | 1 | shmem_recalc_inode |
| loading | R7 is ptr_irq_work invalid negative access: off=-24 | 1 | perf_pending_irq |
| loading | R7 is ptr_irq_work invalid negative access: off=-48 | 1 | perf_pending_disable |
| loading | R7 is ptr_kobject invalid negative access: off=-24 | 1 | pci_slot_release |
| loading | R7 is ptr_list_head invalid negative access: off=-304 | 1 | perf_event_modify_attr |
| loading | R7 is ptr_list_head invalid negative access: off=-92 | 1 | hvc_get_by_index |
| loading | R7 is ptr_rt_rq invalid negative access: off=-384 | 1 | enqueue_top_rt_rq |
| loading | R7 is ptr_task_struct invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | __resched_curr |
| loading | R7 is ptr_work_struct invalid negative access: off=-48 | 1 | srcu_invoke_callbacks |
| loading | R7 is ptr_work_struct invalid negative access: off=-8 | 1 | sync_rcu_do_polled_gp |
| loading | R7 max value is outside of the allowed memory range | 1 | ident_pud_init |
| loading | R7 pointer arithmetic with >>= operator prohibited | 1 | workingset_test_recent |
| loading | R8 is ptr_acpi_table_mrrm invalid variable offset: off=8, var_off=(0x0; 0x1ffff) | 1 | acpi_parse_mrrm |
| loading | R8 is ptr_acpi_walk_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | acpi_ds_obj_stack_pop_and_delete |
| loading | R8 is ptr_bio_vec invalid negative access: off=-8 | 1 | bio_iov_iter_align_down |
| loading | R8 is ptr_btf_decl_tag_index invalid variable offset: off=8, var_off=(0x0; 0x7fffffff0) | 1 | btf_find_next_decl_tag |
| loading | R8 is ptr_btf_type invalid variable offset: off=4, var_off=(0x0; 0xffffc) | 1 | btf_struct_resolve |
| loading | R8 is ptr_callback_head invalid negative access: off=-32 | 1 | rcu_sync_func |
| loading | R8 is ptr_func_instance invalid variable offset: off=40, var_off=(0x0; 0x7fffffff8) | 1 | alloc_frame_masks |
| loading | R8 is ptr_hlist_node invalid negative access: off=-312 | 1 | resend_irqs |
| loading | R8 is ptr_inode invalid negative access: off=-608 | 1 | bdev_alloc |
| loading | R8 is ptr_irq_domain invalid variable offset: off=176, var_off=(0x0; 0x7fffffff8) | 1 | irq_domain_associate_locked |
| loading | R8 is ptr_irq_work invalid negative access: off=-8 | 1 | pid_list_refill_irq |
| loading | R8 is ptr_list_head invalid negative access: off=-40 | 1 | blk_mq_dispatch_rq_list |
| loading | R8 is ptr_list_head invalid negative access: off=-488 | 1 | perf_pmu_unregister |
| loading | R8 is ptr_list_head invalid negative access: off=-560 | 1 | __wakeup_flusher_threads_bdi |
| loading | R8 is ptr_list_head invalid negative access: off=-64 | 1 | shrink_slab |
| loading | R8 is ptr_list_head invalid negative access: off=-72 | 1 | move_expired_inodes |
| loading | R8 is ptr_list_head invalid negative access: off=-88 | 1 | inode_lru_isolate |
| loading | R8 is ptr_poll_table_entry invalid negative access: off=-16 | 1 | poll_freewait |
| loading | R8 is ptr_rb_node invalid negative access: off=-8 | 1 | bdi_get_by_id |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-392 | 1 | dl_rq_change_utilization |
| loading | R8 is ptr_timer_list invalid negative access: off=-40 | 1 | kthread_delayed_work_timer_fn |
| loading | R8 is ptr_work_struct invalid negative access: off=-8 | 1 | process_srcu |
| loading | R8 is ptr_work_struct invalid negative access: off=-90 | 1 | serial_8250_overrun_backoff_work |
| loading | R8 max value is outside of the allowed memory range | 1 | ident_p4d_init |
| loading | R8 pointer &= pointer prohibited | 1 | process_scheduled_works |
| loading | R8 pointer += pointer prohibited | 1 | super_lock |
| loading | R8 pointer arithmetic with >>= operator prohibited | 1 | get_mountpoint |
| loading | R9 32-bit pointer arithmetic prohibited | 1 | tracing_stats_read |
| loading | R9 invalid mem access 'mem_or_null' | 1 | acpi_ex_convert_to_string |
| loading | R9 is ptr_bpf_insn_aux_data invalid variable offset: off=0, var_off=(0x0; 0x3c) | 1 | bpf_prune_dead_branches |
| loading | R9 is ptr_bpf_kfunc_desc_tab invalid variable offset: off=332, var_off=(0x0; 0xfffffffff8) | 1 | bpf_fixup_kfunc_call |
| loading | R9 is ptr_bpf_reg_state invalid variable offset: off=0, var_off=(0x0; 0x7ffffffff8) | 1 | __check_reg_arg |
| loading | R9 is ptr_bpf_verifier_state invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | try_match_pkt_pointers |
| loading | R9 is ptr_hlist_node invalid negative access: off=-40 | 1 | console_flush_all |
| loading | R9 is ptr_list_head invalid negative access: off=-104 | 1 | evict_inodes |
| loading | R9 is ptr_list_head invalid negative access: off=-32 | 1 | elevator_find_get |
| loading | R9 is ptr_list_head invalid negative access: off=-64 | 1 | clocksource_watchdog |
| loading | R9 is ptr_list_head invalid negative access: off=-72 | 1 | writeback_sb_inodes |
| loading | R9 is ptr_poll_table_struct invalid variable offset: off=0, var_off=(0x30; 0x3c0) | 1 | __pollwait |
| loading | R9 is ptr_rb_node invalid negative access: off=-16 | 1 | reclaim_list_global |
| loading | R9 is ptr_trace_pid_list invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | trace_pid_list_set |
| loading | R9 is ptr_tracepoint_func invalid negative access: off=-8 | 1 | tracepoint_add_func |
| loading | R9 pointer += pointer prohibited | 1 | pgdat_balanced |
| loading | access beyond struct bpf_map at off 400 size 8 | 1 | arena_map_mmap |
| loading | access beyond struct bpf_map at off 516 size 4 | 1 | bpf_struct_ops_map_delete_elem |
| loading | access beyond struct device at off 1264 size 4 | 1 | pci_release_dev |
| loading | access beyond struct irq_work at off 80 size 4 | 1 | rb_wake_up_waiters |
| loading | access beyond struct list_head at off 116 size 4 | 1 | mark_mounts_for_expiry |
| loading | access beyond struct list_head at off 136 size 8 | 1 | device_shutdown |
| loading | access beyond struct list_head at off 144 size 4 | 1 | port_fops_open |
| loading | access beyond struct list_head at off 16 size 8 | 1 | workqueue_init_topology |
| loading | access beyond struct list_head at off 32 size 8 | 1 | acpi_turn_off_unused_power_resources |
| loading | access beyond struct list_head at off 44 size 4 | 1 | move_folios_to_lru |
| loading | access beyond struct list_head at off 48 size 4 | 1 | sync_inodes_sb |
| loading | access beyond struct list_head at off 60 size 4 | 1 | shmem_unuse |
| loading | access beyond struct list_head at off 64 size 4 | 1 | sync_bdevs |
| loading | access beyond struct page at off 116 size 4 | 1 | bio_free_pages |
| loading | access beyond struct perf_event at off 1824 size 8 | 1 | bp_constraints_lock |
| loading | access beyond struct timer_list at off 40 size 4 | 1 | entropy_timer |
| loading | access beyond struct uart_port at off 604 size 4 | 1 | serial8250_start_tx |
| loading | access beyond struct work_struct at off 32 size 8 | 1 | flush_to_ldisc |
| loading | access beyond struct work_struct at off 64 size 8 | 1 | rht_deferred_worker |
| loading | access beyond the end of member id (mend:4) in struct cacheinfo with off 0 size 8 | 1 | detect_cache_attributes |
| loading | arg#0 pointer type STRUCT irq_data must point to scalar, or struct with scalar | 1 | hpet_clkevt_msi_resume |
| loading | arg#0 pointer type STRUCT ns_common must point to scalar, or struct with scalar | 1 | nsfs_evict |
| loading | arg#1 has pointer tag, but is not a pointer type | 1 | zero_fill_bio_iter |
| loading | arg#1 reference type('STRUCT console') is ambiguous | 1 | show_console_dev |
| loading | arg#1 reference type('STRUCT irq_info') is ambiguous | 1 | serial8250_interrupt |
| loading | arg#2 has pointer tag, but is not a pointer type | 1 | check_cand_cache |
| loading | arg#3 has pointer tag, but is not a pointer type | 1 | adjust_scalar_min_max_vals |
| loading | arg#5 has pointer tag, but is not a pointer type | 1 | arg_track_join |
| loading | cannot access ptr member first with moff 0 in struct hlist_head with off 0 size 4 | 1 | watchdog_check_skew_remote |
| loading | cannot access ptr member host with moff 0 in struct address_space with off 0 size 4 | 1 | dup_mmap |
| loading | cannot access ptr member next with moff 0 in struct callback_head with off 0 size 4 | 1 | detach_task_ctx_data |
| loading | cannot access ptr member root with moff 0 in struct anon_vma with off 0 size 4 | 1 | anon_vma_fork |
| loading | cannot find address for kernel function s_next.8138 | 1 | s_start.8136 |
| loading | cannot find address for kernel function s_next.8598 | 1 | s_start.8596 |
| loading | cannot find address for kernel function t_next.8593 | 1 | t_start.8591 |
| loading | cannot find address for kernel function t_show.8600 | 1 | s_show.8599 |
| loading | dereference of modified percpu_ptr_ ptr R1 off=256 disallowed | 1 | fixup_irqs |
| loading | dereference of modified percpu_ptr_ ptr R1 off=8 disallowed | 1 | lapic_online |
| loading | dereference of modified percpu_ptr_or_null_ ptr R1 off=1 disallowed | 1 | refresh_cpu_vm_stats |
| loading | infinite loop detected at insn 1082 | 1 | early_root_info_init |
| loading | infinite loop detected at insn 1090 | 1 | amd_postcore_init |
| loading | infinite loop detected at insn 1093 | 1 | __initstub__kmod_amd_bus__343_412_amd_postcore_init2 |
| loading | infinite loop detected at insn 228 | 1 | show_all_workqueues |
| loading | infinite loop detected at insn 357 | 1 | show_pwq |
| loading | infinite loop detected at insn 39 | 1 | acpi_power_off_list |
| loading | infinite loop detected at insn 42 | 1 | acpi_power_on_list |
| loading | infinite loop detected at insn 49 | 1 | seq_buf_do_printk |
| loading | infinite loop detected at insn 52 | 1 | setup_boot_kprobe_events |
| loading | infinite loop detected at insn 55 | 1 | tracing_wait_pipe |
| loading | invalid access to memory, mem_size=1 off=20 size=1 | 1 | serial_show |
| loading | invalid access to memory, mem_size=1 off=24 size=4 | 1 | bpf_core_calc_field_relo |
| loading | invalid access to memory, mem_size=1 off=24 size=8 | 1 | wrmsr_unchecked_emit |
| loading | invalid access to memory, mem_size=1 off=5 size=1 | 1 | mac_address_string |
| loading | invalid access to memory, mem_size=1 off=5 size=8 | 1 | window_open_emit |
| loading | invalid access to memory, mem_size=1 off=511 size=1 | 1 | lookup_symbol_name |
| loading | invalid access to memory, mem_size=1 off=8 size=4 | 1 | scan_containers |
| loading | invalid access to memory, mem_size=10 off=10 size=1 | 1 | acpi_ex_convert_to_object_type_string |
| loading | invalid access to memory, mem_size=112 off=112 size=8 | 1 | free_instance |
| loading | invalid access to memory, mem_size=12 off=16 size=8 | 1 | btf_enum64_show |
| loading | invalid access to memory, mem_size=12 off=20 size=4 | 1 | check_zero_holes |
| loading | invalid access to memory, mem_size=1216 off=1216 size=8 | 1 | set_tlb_ubc_flush_pending |
| loading | invalid access to memory, mem_size=15 off=32 size=8 | 1 | acpi_ev_notify_dispatch |
| loading | invalid access to memory, mem_size=16 off=0 size=4088 | 1 | bpf_iter_bits_new |
| loading | invalid access to memory, mem_size=16 off=16 size=4 | 1 | rb_validate_buffer |
| loading | invalid access to memory, mem_size=16 off=24 size=8 | 1 | match_token |
| loading | invalid access to memory, mem_size=16 off=32 size=8 | 1 | intel_pmu_lbr_restore |
| loading | invalid access to memory, mem_size=160 off=160 size=8 | 1 | workqueue_sysfs_register |
| loading | invalid access to memory, mem_size=160 off=184 size=8 | 1 | sg_pool_alloc |
| loading | invalid access to memory, mem_size=168 off=168 size=8 | 1 | rethook_trampoline_handler |
| loading | invalid access to memory, mem_size=176 off=224 size=8 | 1 | probes_profile_seq_show |
| loading | invalid access to memory, mem_size=19 off=27 size=8 | 1 | pnpacpi_parse_allocated_vendor |
| loading | invalid access to memory, mem_size=2 off=3 size=1 | 1 | perf_tp_event |
| loading | invalid access to memory, mem_size=2 off=5 size=1 | 1 | __static_call_validate |
| loading | invalid access to memory, mem_size=2096 off=2104 size=8 | 1 | acpi_mp_setup_reset |
| loading | invalid access to memory, mem_size=21 off=21 size=4 | 1 | pnpacpi_parse_ext_irq_option |
| loading | invalid access to memory, mem_size=224 off=228 size=4 | 1 | blk_mq_get_hctx_node |
| loading | invalid access to memory, mem_size=2344872 off=2345576 size=4 | 1 | mark_fastcall_patterns |
| loading | invalid access to memory, mem_size=2344872 off=2345632 size=4 | 1 | check_abnormal_return |
| loading | invalid access to memory, mem_size=2368 off=2384 size=8 | 1 | copy_xstate_to_uabi_buf |
| loading | invalid access to memory, mem_size=2387 off=2387 size=1 | 1 | acpi_ut_match_predefined_method |
| loading | invalid access to memory, mem_size=24 off=24 size=8 | 1 | longest_prefix_match |
| loading | invalid access to memory, mem_size=24 off=32 size=8 | 1 | acpi_eval_osc |
| loading | invalid access to memory, mem_size=24 off=48 size=4 | 1 | vfs_dedupe_file_range |
| loading | invalid access to memory, mem_size=24 off=620 size=4 | 1 | perf_event_groups_first |
| loading | invalid access to memory, mem_size=256 off=-108 size=4 | 1 | remove_entity_load_avg |
| loading | invalid access to memory, mem_size=256 off=256 size=1 | 1 | reserve_mem_find_by_name_nolock |
| loading | invalid access to memory, mem_size=256 off=256 size=4 | 1 | hpet_clkevt_set_state_periodic |
| loading | invalid access to memory, mem_size=272 off=272 size=8 | 1 | rb_free |
| loading | invalid access to memory, mem_size=304 off=304 size=1 | 1 | pnp_fixup_device |
| loading | invalid access to memory, mem_size=312 off=312 size=8 | 1 | invoke_bpf |
| loading | invalid access to memory, mem_size=3136 off=3332 size=4 | 1 | univ8250_console_match |
| loading | invalid access to memory, mem_size=3136 off=3432 size=4 | 1 | serial8250_register_ports |
| loading | invalid access to memory, mem_size=3136 off=3480 size=8 | 1 | serial8250_remove |
| loading | invalid access to memory, mem_size=32 off=200 size=8 | 1 | mnt_may_suid |
| loading | invalid access to memory, mem_size=320 off=320 size=4 | 1 | array_map_mem_usage |
| loading | invalid access to memory, mem_size=320 off=320 size=8 | 1 | ringbuf_map_mem_usage |
| loading | invalid access to memory, mem_size=320 off=336 size=4 | 1 | stack_map_mem_usage |
| loading | invalid access to memory, mem_size=320 off=384 size=4 | 1 | operations_memory |
| loading | invalid access to memory, mem_size=320 off=424 size=8 | 1 | trie_mem_usage |
| loading | invalid access to memory, mem_size=320 off=516 size=4 | 1 | bpf_map_copy_value |
| loading | invalid access to memory, mem_size=320 off=824 size=4 | 1 | htab_map_mem_usage |
| loading | invalid access to memory, mem_size=336 off=336 size=1 | 1 | identify_cpu |
| loading | invalid access to memory, mem_size=3928 off=4080 size=8 | 1 | kswapd |
| loading | invalid access to memory, mem_size=4 off=16 size=8 | 1 | __wrmsr_on_cpu |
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
| loading | invalid access to memory, mem_size=5 off=5 size=1 | 1 | pnpacpi_parse_dma_option |
| loading | invalid access to memory, mem_size=512 off=-48 size=8 | 1 | proc_lookup |
| loading | invalid access to memory, mem_size=512 off=-640 size=8 | 1 | blkdev_iomap_begin |
| loading | invalid access to memory, mem_size=512 off=-648 size=8 | 1 | bd_yield_claim |
| loading | invalid access to memory, mem_size=512 off=512 size=8 | 1 | __trace_early_add_events |
| loading | invalid access to memory, mem_size=6 off=6 size=1 | 1 | oops_setup |
| loading | invalid access to memory, mem_size=64 off=104 size=4 | 1 | vp_active_vq |
| loading | invalid access to memory, mem_size=64 off=64 size=4 | 1 | pcpu_dump_alloc_info |
| loading | invalid access to memory, mem_size=64 off=96 size=8 | 1 | dev_uevent_filter |
| loading | invalid access to memory, mem_size=7 off=7 size=1 | 1 | pnpacpi_parse_irq_option |
| loading | invalid access to memory, mem_size=8 off=-8 size=8 | 1 | argv_free |
| loading | invalid access to memory, mem_size=8 off=1 size=8 | 1 | __bitmap_shift_left |
| loading | invalid access to memory, mem_size=8 off=12 size=4 | 1 | print_bpf_insn |
| loading | invalid access to memory, mem_size=8 off=16 size=8 | 1 | param_array_free |
| loading | invalid access to memory, mem_size=8 off=24 size=8 | 1 | free_pids |
| loading | invalid access to memory, mem_size=8 off=4 size=8 | 1 | acpi_parse_lapic_addr_ovr |
| loading | invalid access to memory, mem_size=8 off=8 size=2 | 1 | acpi_parse_int_src_ovr |
| loading | invalid access to memory, mem_size=80 off=104 size=8 | 1 | bpf_tracing_link_show_fdinfo |
| loading | invalid access to memory, mem_size=80 off=252 size=4 | 1 | setup_xstate_cache |
| loading | invalid access to memory, mem_size=80 off=80 size=4 | 1 | irq_create_of_mapping |
| loading | invalid access to memory, mem_size=80 off=96 size=8 | 1 | bpf_tracing_link_fill_link_info |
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
| loading | invalid func unknown#1680 | 1 | bad_area_access_error |
| loading | invalid func unknown#1760 | 1 | do_syscall_64 |
| loading | invalid func unknown#2208 | 1 | __x64_sys_gettimeofday |
| loading | invalid func unknown#2216 | 1 | ptrace_readdata |
| loading | invalid func unknown#2392 | 1 | exc_page_fault |
| loading | invalid func unknown#2928 | 1 | x64_setup_rt_frame |
| loading | invalid func unknown#2976 | 1 | elf_load |
| loading | invalid func unknown#3168 | 1 | exc_device_not_available |
| loading | invalid func unknown#3264 | 1 | generic_map_delete_batch |
| loading | invalid func unknown#3344 | 1 | xfpregs_set |
| loading | invalid func unknown#3736 | 1 | generic_map_update_batch |
| loading | invalid func unknown#4032 | 1 | __x64_sys_capget |
| loading | invalid func unknown#4056 | 1 | exit_robust_list |
| loading | invalid func unknown#4312 | 1 | __x64_sys_sched_getattr |
| loading | invalid func unknown#5208 | 1 | ptrace_request |
| loading | invalid func unknown#5392 | 1 | perf_read |
| loading | invalid func unknown#584 | 1 | __pi_startup_64_setup_gdt_idt |
| loading | invalid func unknown#616 | 1 | fpu_xstate_prctl |
| loading | invalid func unknown#6432 | 1 | task_non_contending |
| loading | invalid read from stack R1 off=-53 size=255 | 1 | smp_text_poke_quiescent_transaction |
| loading | invalid read from stack R2 off=0 size=8 | 1 | mapping_try_invalidate |
| loading | invalid read from stack R2 off=80 size=4 | 1 | propagate_umount |
| loading | invalid read from stack R3 off=0 size=1 | 1 | record_print_text |
| loading | invalid read from stack R4 off=0 size=1 | 1 | x86_pmu_commit_txn |
| loading | invalid read from stack R6 off=0 size=8 | 1 | truncate_inode_pages_range |
| loading | invalid read from stack R6 off=72 size=8 | 1 | bus_sort_breadthfirst |
| loading | invalid read from stack R9 off=0 size=1 | 1 | pidfs_fh_to_dentry |
| loading | invalid read from stack R9 off=8 size=1 | 1 | print_reg_state |
| loading | invalid read from stack R9 off=8 size=4 | 1 | init_memory_mapping |
| loading | invalid variable-offset write to stack R5 var_off=(0x0; 0xfffffffffffffffe) off=0 size=2 | 1 | zlib_inflate_table |
| loading | invalid write to stack R0 off=0 size=4 | 1 | irq_domain_xlate_twocell |
| loading | invalid write to stack R2 off=0 size=1 | 1 | hvc_console_print |
| loading | invalid write to stack R6 off=0 size=4 | 1 | irq_domain_xlate_twothreecell |
| loading | math between mem_or_null pointer and 2147483648 is not allowed | 1 | pgd_free |
| loading | math between mem_or_null pointer and 2305843009213693951 is not allowed | 1 | rcu_barrier_handler |
| loading | math between percpu_mem pointer and -2110074880 is not allowed | 1 | free_percpu |
| loading | math between ptr_ pointer and register with unbounded min value is not allowed | 1 | __alloc_frozen_pages_noprof |
| loading | math between rdonly_mem pointer and 2147483648 is not allowed | 1 | early_ioremap_init |
| loading | math between rdonly_mem pointer and 7046029254386353131 is not allowed | 1 | kernfs_fop_release |
| loading | mem pointer offset -4294967295 is not allowed | 1 | bio_free |
| loading | mem_or_null pointer offset -9223372036854775808 is not allowed | 1 | get_kthread_comm |
| loading | misaligned access off (0x0; 0x7fffffff)+0 size 4 | 1 | __bpf_obj_drop_impl |
| loading | negative offset trusted_ptr_ ptr R1 off=-16 disallowed | 1 | __perf_remove_from_context |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_destroy | 1 | kmem_cache_iter_seq_stop |
| loading | program must be sleepable to call sleepable kfunc bpf_iter_kmem_cache_next | 1 | kmem_cache_iter_seq_next |
| loading | rdonly_mem pointer offset -4294967294 is not allowed | 1 | inflate_fast |
| loading | recursive call from __bpf_core_types_are_compat() to __bpf_core_types_are_compat() | 1 | __bpf_core_types_are_compat |
| loading | recursive call from __bpf_core_types_match() to __bpf_core_types_match() | 1 | __bpf_core_types_match |
| loading | recursive call from __btf_type_is_scalar_struct() to __btf_type_is_scalar_struct() | 1 | __btf_type_is_scalar_struct |
| loading | recursive call from __change_page_attr_set_clr() to __change_page_attr_set_clr() | 1 | __change_page_attr_set_clr |
| loading | recursive call from __fw_devlink_link_to_suppliers() to __fw_devlink_link_to_suppliers() | 1 | __fw_devlink_link_to_suppliers |
| loading | recursive call from __fw_devlink_relax_cycles() to __fw_devlink_relax_cycles() | 1 | __fw_devlink_relax_cycles |
| loading | recursive call from __irq_domain_activate_irq() to __irq_domain_activate_irq() | 1 | __irq_domain_activate_irq |
| loading | recursive call from __pci_bus_assign_resources() to __pci_bus_assign_resources() | 1 | __pci_bus_assign_resources |
| loading | recursive call from __pci_bus_lock() to __pci_bus_lock() | 1 | __pci_bus_lock |
| loading | recursive call from __pci_bus_size_bridges() to __pci_bus_size_bridges() | 1 | __pci_bus_size_bridges |
| loading | recursive call from __pci_bus_trylock() to __pci_bus_trylock() | 1 | __pci_bus_trylock |
| loading | recursive call from __pci_bus_unlock() to __pci_bus_unlock() | 1 | __pci_bus_unlock |
| loading | recursive call from __pci_walk_bus() to __pci_walk_bus() | 1 | __pci_walk_bus |
| loading | recursive call from __pci_walk_bus_reverse() to __pci_walk_bus_reverse() | 1 | __pci_walk_bus_reverse |
| loading | recursive call from __release_child_resources() to __release_child_resources() | 1 | __release_child_resources |
| loading | recursive call from __sprint_symbol() to vsnprintf() | 1 | vsnprintf |
| loading | recursive call from acpi_destroy_nondev_subnodes() to acpi_destroy_nondev_subnodes() | 1 | acpi_destroy_nondev_subnodes |
| loading | recursive call from acpi_ex_do_debug_object() to acpi_ex_do_debug_object() | 1 | acpi_ex_do_debug_object |
| loading | recursive call from acpi_expose_nondev_subnodes() to acpi_expose_nondev_subnodes() | 1 | acpi_expose_nondev_subnodes |
| loading | recursive call from acpi_hide_nondev_subnodes() to acpi_hide_nondev_subnodes() | 1 | acpi_hide_nondev_subnodes |
| loading | recursive call from acpi_tie_nondev_subnodes() to acpi_tie_nondev_subnodes() | 1 | acpi_tie_nondev_subnodes |
| loading | recursive call from acpi_untie_nondev_subnodes() to acpi_untie_nondev_subnodes() | 1 | acpi_untie_nondev_subnodes |
| loading | recursive call from bpf_native_classes() to bpf_native_classes() | 1 | bpf_native_classes |
| loading | recursive call from btf_find_by_name_kind() to btf_find_by_name_kind() | 1 | btf_find_by_name_kind |
| loading | recursive call from btf_find_field_one() to btf_find_struct_field() | 1 | btf_find_struct_field |
| loading | recursive call from btf_integer_return_mask() to btf_integer_return_mask() | 1 | btf_integer_return_mask |
| loading | recursive call from btf_native_scalar_storage() to btf_native_scalar_storage() | 1 | btf_native_scalar_storage |
| loading | recursive call from clobber_stack_argument() to clobber_stack_argument() | 1 | clobber_stack_argument |
| loading | recursive call from device_is_dependent() to device_is_dependent() | 1 | device_is_dependent |
| loading | recursive call from device_reorder_to_tail() to device_reorder_to_tail() | 1 | device_reorder_to_tail |
| loading | recursive call from do_clear_cpu_cap() to do_clear_cpu_cap() | 1 | do_clear_cpu_cap |
| loading | recursive call from emit_bpf_dispatcher() to emit_bpf_dispatcher() | 1 | emit_bpf_dispatcher |
| loading | recursive call from entry_free() to entry_free() | 1 | entry_free |
| loading | recursive call from eventfs_remove_rec() to eventfs_remove_rec() | 1 | eventfs_remove_rec |
| loading | recursive call from fw_devlink_parse_fwtree() to fw_devlink_parse_fwtree() | 1 | fw_devlink_parse_fwtree |
| loading | recursive call from fw_devlink_purge_absent_suppliers() to fw_devlink_purge_absent_suppliers() | 1 | fw_devlink_purge_absent_suppliers |
| loading | recursive call from fwnode_graph_get_next_endpoint() to fwnode_graph_get_next_endpoint() | 1 | fwnode_graph_get_next_endpoint |
| loading | recursive call from genradix_free_recurse() to genradix_free_recurse() | 1 | genradix_free_recurse |
| loading | recursive call from kernfs_put() to kernfs_put() | 1 | kernfs_put |
| loading | recursive call from nested_table_free() to nested_table_free() | 1 | nested_table_free |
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
| loading | recursive call from put_ctx() to put_ctx() | 1 | put_ctx |
| loading | recursive call from ring_buffer_wake_waiters() to ring_buffer_wake_waiters() | 1 | ring_buffer_wake_waiters |
| loading | recursive call from set_pcie_cxl() to set_pcie_cxl() | 1 | set_pcie_cxl |
| loading | same insn cannot be used with different pointers (mem vs ptr_) | 1 | __build_all_zonelists |
| loading | same insn cannot be used with different pointers (rdonly_untrusted_mem vs untrusted_ptr_) | 1 | __send_signal_locked |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs ptr_) | 1 | intel_ds_pebs_init |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs rcu_untrusted_ptr_) | 1 | unregister_ftrace_export |
| loading | same insn cannot be used with different pointers (trusted_ptr_ vs rdonly_trusted_ptr_) | 1 | pci_setup |
| loading | same insn cannot be used with different pointers (untrusted_ptr_ vs rdonly_trusted_ptr_) | 1 | acpi_remove_sci_handler |
| loading | sleepable global function __sys_bpf() called in non-sleepable prog | 1 | __x64_sys_bpf |
| loading | sleepable global function copy_clone_args_from_user() called in non-sleepable prog | 1 | __x64_sys_clone3 |
| loading | sleepable global function copy_strings() called in non-sleepable prog | 1 | do_execveat_common |
| loading | sleepable global function ioctl_preallocate() called in non-sleepable prog | 1 | file_ioctl |
| loading | sleepable global function mem_rw() called in non-sleepable prog | 1 | mem_read |
| loading | sleepable global function wants_mount_setattr() called in non-sleepable prog | 1 | __x64_sys_mount_setattr |
| loading | trusted_ptr_ pointer offset -4294967295 is not allowed | 1 | bpf_list_head_free |
| loading | value -12884901888 makes trusted_ptr_ pointer be out of bounds | 1 | __collect_linked_regs |
| loading | value -137438953472 makes mem pointer be out of bounds | 1 | _pci_assign_resource |
| loading | value -137438953472 makes rdonly_mem pointer be out of bounds | 1 | trace_adjust_address |
| loading | value -154618822656 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | module_get_offset_and_type |
| loading | value -17179869184 makes mem_or_null pointer be out of bounds | 1 | gup_fast_pud_leaf |
| loading | value -17592186044416 makes ptr_ pointer be out of bounds | 1 | __ftrace_trace_stack |
| loading | value -3298534883328 makes percpu_ptr_ pointer be out of bounds | 1 | bpf_try_get_buffers |
| loading | value -34359738368 makes mem pointer be out of bounds | 1 | vmemmap_populate_compound_pages |
| loading | value -34359738368 makes ptr_ pointer be out of bounds | 1 | queued_spin_lock_slowpath |
| loading | value -34359738368 makes ptr_or_null_ pointer be out of bounds | 1 | enqueue_task_rt |
| loading | value -34359738368 makes trusted_ptr_or_null_ pointer be out of bounds | 1 | __move_freepages_block |
| loading | value -360777252864 makes percpu_ptr_ pointer be out of bounds | 1 | bpf_event_output |
| loading | value -4294967295 makes mem_or_null pointer be out of bounds | 1 | vring_new_virtqueue |
| loading | value -4294967296 makes fp pointer be out of bounds | 1 | intel_pmu_drain_pebs_nhm |
| loading | value -51539607552 makes mem pointer be out of bounds | 1 | setup_arch_pebs_sample_data |
| loading | value -51539607552 makes ptr_ pointer be out of bounds | 1 | intel_guest_get_msrs |
| loading | value -51539607552 makes ptr_or_null_ pointer be out of bounds | 1 | smp_text_poke_batch_add |
| loading | value -549755813888 makes ptr_ pointer be out of bounds | 1 | bpf_perf_event_output |
| loading | value -68719476736 makes mem pointer be out of bounds | 1 | pcpu_block_refresh_hint |
| loading | value -68719476736 makes rdonly_mem pointer be out of bounds | 1 | reserve_mem |
| loading | value -68719476736 makes trusted_ptr_ pointer be out of bounds | 1 | acpi_power_transition |
| loading | value -8589934592 makes fp pointer be out of bounds | 1 | intel_pmu_lbr_save_brstack |
| loading | value 4294967292 makes rdonly_mem pointer be out of bounds | 1 | acpi_ps_get_next_package_length |
| loading | variable percpu_ptr_ access var_off=(0x0; 0x3fffffffc) disallowed | 1 | handle_softirqs |
| loading | variable percpu_ptr_or_null_ access var_off=(0x0; 0x1ffffffff) disallowed | 1 | dec_node_page_state |
| loading | variable percpu_ptr_or_null_ access var_off=(0x6; 0x1) disallowed | 1 | inc_node_page_state |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| — | None recorded at this stage | — | — |

Result: verified.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.
