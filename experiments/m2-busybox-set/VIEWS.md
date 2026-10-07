# Pipe kernel views: source reachability and bindings

> P10/VIEWS work is deferred under the [current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster); this census is frozen.

**Read-only candidates, not an ownership proof.** Original Linux `2d3e88d9f`, LLVM18.1.3, saved canonical linked IR/raw BTF. No type is certified to have only view-private instances. There is no admission, runtime view or KVM gain. [P10 milestone](MILESTONE.md#per-process-part-of-the-first-milestone).

## Scope and method

The measured MC-expanded pipe envelope has 3,066 names: 2,921 defined IR bodies scanned and 145 unavailable bodies. Its 423 original indirect-call functions and opaque assembly remain open. This is the existing conservative envelope, not an exact complete subsystem closure. The census additionally scans the whole module for positive nominal/GEP users of these records outside that envelope; it does not resolve their complete call graphs.

C++ LLVM/libbpf records 728 BTF record candidates, 133 allocator-family call sites, 3,651 pointer stores and 2,873 referenced globals (1,096 mutable declarations). 2,117 pointer stores lack even a nominal destination type. Actual nonempty initializer slots and immediate switch-case calls give 793 binding candidates; they include other tables reached through the broad closure, not only pipe tables.

BTF function/global declarations provide nominal pointer hints. Pointer-field loads require a unique constant-offset candidate; unions remain ambiguous. GEP record spellings and byte sizes are candidates, not exact source identity, object bounds or ownership. Allocation-use walks follow pointer casts/GEPs and retain mixed PHI/select uses and every observed store/return/call sink; they do not prove escape absence or interprocedural ownership. Table member candidates require matching BTF/IR offsets; literal array indices and switch constants are read from LLVM, never source/header text.

## Level-2 candidates: instances behind creating-object operations

| BTF record | Bytes | Users inside / positive candidates outside envelope | Allocation-use evidence | Ownership result |
| --- | ---: | ---: | --- | --- |
| `pipe_inode_info` / ID48815 | 168 | 30 / 34 | `alloc_pipe_info` | Candidate for anonymous-pipe instances; private reachability unproved |
| `pipe_buffer` / ID48807 | 40 | 13 / 20 | `pipe_resize_ring` | Candidate for anonymous-pipe instances; private reachability unproved |

`alloc_pipe_info` has allocation-use candidates for the 168-byte pipe record and its embedded mutex, plus a returned pointer and unresolved publication sinks. `create_pipe_files` stores its nominal returned pipe pointer at an inode union offset whose alternatives include `i_pipe`; the active union arm is not proven by this census. It stores `pipeanon_fops` at the inode operation union and publishes file pointers through its output argument. `pipe_resize_ring` stores a newly allocated ring in the source-declared `pipe_inode_info.bufs` field; the ring supplies the 40-byte `pipe_buffer` candidate. These are positive allocation/holder observations, not a creator-task-only reachability result.

No directly referenced BTF global root is observed for either pipe record in the selected envelope. This absence is **not** no-escape evidence. Files and descriptors may be inherited or passed; named FIFOs share inode-associated pipe state through the filesystem namespace. `file.private_data` is an erased pointer payload, and inode union alternatives remain unresolved. The private candidate is a proved object/operation domain, not every object with the same BTF type and not the current task alone. Existing file/inode layouts are also used by other subsystems and cannot become private merely because one pipe instance refers to them.

Positive users outside the envelope include splice/tee/buffer operations and vmsplice. They must be accounted for in the ownership interface, callback target set and layout-update drain; they cannot be excluded by choosing the fs/pipe.c seeds. A caller may reach a private domain through its opaque operations, but direct layout users in another component require an explicit compatible link and update plan. There is no source field that already proves a kernel-view owner.

### Declared links from the candidate records

| Record.member | BTF target / containment | Meaning for the proof |
| --- | --- | --- |
| `pipe_inode_info.mutex` | Embedded ID46595 | Containing-object state; whole type can also have unrelated instances |
| `pipe_inode_info.rd_wait` | Embedded ID58661 | Containing-object state; whole type can also have unrelated instances |
| `pipe_inode_info.wr_wait` | Embedded ID58661 | Containing-object state; whole type can also have unrelated instances |
| `pipe_inode_info.tmp_page[2]` | `page` / ID47304 | Reachable referent/code interface; no private ownership inferred |
| `pipe_inode_info.fasync_readers` | `fasync_struct` / ID40391 | Reachable referent/code interface; no private ownership inferred |
| `pipe_inode_info.fasync_writers` | `fasync_struct` / ID40391 | Reachable referent/code interface; no private ownership inferred |
| `pipe_inode_info.bufs` | `pipe_buffer` / ID48807 | Reachable referent/code interface; no private ownership inferred |
| `pipe_inode_info.user` | `user_struct` / ID58010 | Reachable referent/code interface; no private ownership inferred |
| `pipe_buffer.page` | `page` / ID47304 | Reachable referent/code interface; no private ownership inferred |
| `pipe_buffer.ops` | `pipe_buf_operations` / ID48806 | Reachable referent/code interface; no private ownership inferred |

In particular, ring cells refer to pages and buffer-operation code; pipe state refers to user accounting, temporary pages and async notifications. Page/folio ownership can change through splice/buffer operations, so per-pipe storage cannot privatize the page allocator or its layout. A user-accounting pointer is not a creator-exclusive user instance. Embedded locks/wait heads require the source synchronization and restart protocol; their BTF containment alone supplies neither lifetime nor callback retirement.

### Other allocation-use record candidates

These are all record spellings/sizes reached from allocator-result uses in the selected closure. Interior GEPs, merged results and shared backing objects can appear. None is certified level 2.

| BTF record | Allocation-use functions | Mutable global root also observed? |
| --- | --- | --- |
| `acpi_common_state` / ID29309 | `acpi_ut_create_generic_state` | Not observed; no absence proof |
| `acpi_evaluate_info` / ID29681 | `acpi_ds_call_control_method`, `acpi_evaluate_object` | Not observed; no absence proof |
| `acpi_namespace_node` / ID30390 | `acpi_ns_create_node` | Yes |
| `acpi_parse_obj_common` / ID30626 | `acpi_ps_alloc_op` | Not observed; no absence proof |
| `acpi_pld_info` / ID30668 | `acpi_decode_pld_buffer` | Not observed; no absence proof |
| `acpi_walk_state` / ID31400 | `acpi_ds_create_walk_state` | Not observed; no absence proof |
| `anon_vma` / ID31931 | `__anon_vma_prepare` | Not observed; no absence proof |
| `anon_vma_chain` / ID31933 | `__anon_vma_prepare` | Not observed; no absence proof |
| `class_dir` / ID35757 | `get_device_parent` | Not observed; no absence proof |
| `ctl_dir` / ID37141 | `__register_sysctl_table` | Not observed; no absence proof |
| `ctl_table` / ID37143 | `insert_header` | Not observed; no absence proof |
| `ctl_table_header` / ID37144 | `__register_sysctl_table`, `insert_header` | Not observed; no absence proof |
| `dentry` / ID37434 | `__d_alloc` | Not observed; no absence proof |
| `dentry` / ID37435 | `__d_alloc` | Not observed; no absence proof |
| `device_link` / ID37787 | `device_link_add` | Not observed; no absence proof |
| `device_physical_location` / ID37833 | `dev_add_physical_location` | Not observed; no absence proof |
| `device_private` / ID37838 | `device_add` | Not observed; no absence proof |
| `dynevent_arg` / ID38679 | `acpi_ns_create_node`, `acpi_ut_allocate_object_desc_dbg` | Not observed; no absence proof |
| `external_name` / ID40351 | `__d_alloc` | Not observed; no absence proof |
| `fdtable` / ID40442 | `alloc_fdtable` | Not observed; no absence proof |
| `fs_context` / ID41285 | `alloc_fs_context` | Not observed; no absence proof |
| `fwnode_handle` / ID41803 | `__irq_domain_alloc_fwnode` | Not observed; no absence proof |
| `fwnode_handle` / ID41804 | `__irq_domain_alloc_fwnode` | Not observed; no absence proof |
| `fwnode_link` / ID41811 | `__fwnode_link_add` | Not observed; no absence proof |
| `hpet_channel` / ID42549 | `hpet_enable` | Not observed; no absence proof |
| `irq_common_data` / ID44176 | `alloc_desc` | Not observed; no absence proof |
| `irq_data` / ID44184 | `irq_domain_alloc_irqs_locked` | Not observed; no absence proof |
| `irq_desc` / ID44188 | `alloc_desc` | Not observed; no absence proof |
| `irq_domain` / ID44194 | `__irq_domain_instantiate` | Yes |
| `irq_pin_list` / ID44307 | `add_pin_to_irq_node` | Not observed; no absence proof |
| `irqaction` / ID44370 | `__setup_irq`, `request_threaded_irq` | Yes |
| `irqchip_fwid` / ID44371 | `__irq_domain_alloc_fwnode` | Not observed; no absence proof |
| `kallsyms_data` / ID44555 | `acpi_ut_add_address_range` | Not observed; no absence proof |
| `kernfs_iattrs` / ID44732 | `__kernfs_iattrs` | Not observed; no absence proof |
| `kernfs_node` / ID44754 | `__kernfs_new_node` | Not observed; no absence proof |
| `kernfs_node` / ID44755 | `__kernfs_new_node` | Yes |
| `klist` / ID44869 | `device_add` | Not observed; no absence proof |
| `kmsg_dumper` / ID44961 | `acpi_bind_one` | Not observed; no absence proof |
| `kobj_uevent_env` / ID45007 | `kobject_synth_uevent`, `uevent_show` | Not observed; no absence proof |
| `kobject` / ID45009 | `get_device_parent` | Yes |
| `kobject` / ID45010 | `get_device_parent` | Yes |
| `kthread_create_info` / ID45148 | `__kthread_create_on_node` | Not observed; no absence proof |
| `list_head` / ID45461 | `__irq_domain_instantiate`, `__send_signal_locked`, `acpi_bind_one`, `add_pin_to_irq_node`, `alloc_super`, `proc_reg_open` | Yes |
| `list_lru_one` / ID45473 | `alloc_super` | Not observed; no absence proof |
| `maple_arange_64` / ID45735 | `mas_wr_store_entry` | Not observed; no absence proof |
| `maple_copy` / ID45736 | `mas_wr_store_entry` | Not observed; no absence proof |
| `maple_range_64` / ID45742 | `mas_new_root`, `mas_root_expand`, `mas_wr_store_entry` | Not observed; no absence proof |
| `mount` / ID46414 | `alloc_vfsmnt` | Not observed; no absence proof |
| `mutex` / ID46595 | `alloc_pipe_info` | Yes |
| `obs_kernel_param` / ID47126 | `register_sys_off_handler` | Not observed; no absence proof |
| `page` / ID47304 | `free_percpu` | Not observed; no absence proof |
| `page` / ID47305 | `free_percpu` | Not observed; no absence proof |
| `page_frag` / ID47329 | `copy_splice_read`, `iter_file_splice_write` | Not observed; no absence proof |
| `page_frag` / ID47330 | `copy_splice_read`, `iter_file_splice_write` | Not observed; no absence proof |
| `pde_opener` / ID47761 | `proc_reg_open` | Not observed; no absence proof |
| `pipe_buffer` / ID48807 | `pipe_resize_ring` | Not observed; no absence proof |
| `pipe_inode_info` / ID48815 | `alloc_pipe_info` | Not observed; no absence proof |
| `proc_dir_entry` / ID49764 | `__proc_create` | Yes |
| `pseudo_fs_context` / ID50165 | `init_pseudo` | Not observed; no absence proof |
| `pt_address_range` / ID50265 | `memblock_double_array` | Not observed; no absence proof |
| `seq_file` / ID52225 | `seq_open` | Not observed; no absence proof |
| `seq_file` / ID52226 | `seq_open` | Not observed; no absence proof |
| `shrinker` / ID53083 | `shrinker_alloc` | Not observed; no absence proof |
| `sigqueue` / ID53119 | `__send_signal_locked` | Not observed; no absence proof |
| `slab_sheaf` / ID53274 | `kmem_cache_prefill_sheaf` | Not observed; no absence proof |
| `stat_node` / ID53688 | `insert_header` | Not observed; no absence proof |
| `super_block` / ID53907 | `alloc_super` | Not observed; no absence proof |
| `super_block` / ID53908 | `alloc_super` | Not observed; no absence proof |
| `sys_off_handler` / ID54091 | `register_sys_off_handler` | Yes |
| `trace_event_functions` / ID55494 | `single_open` | Not observed; no absence proof |
| `vm_struct` / ID58375 | `__get_vm_area_node` | Not observed; no absence proof |
| `vm_struct` / ID58376 | `__get_vm_area_node` | Not observed; no absence proof |
| `vmap_area` / ID58449 | `alloc_vmap_area`, `pcpu_get_vm_areas`, `va_alloc` | Yes |
| `xa_node` / ID59178 | `__radix_tree_preload`, `radix_tree_node_alloc`, `xas_alloc`, `xas_nomem` | Not observed; no absence proof |

## Level 3: common global state and external referents

Run queues (`runqueues`), allocator/node state (`contig_page_data`, cache globals), initial/current task state, common memory maps and system workqueues are positive shared-storage roots reached by the closure. Scalar pipe limits/accounting policy and `pipe_mnt` are shared source globals as well. A source global is one storage root in this image, not a per-task replica. Some roots are binding/configuration objects rather than mutable payload; the raw declaration/constant flag is retained. A record with a global instance can also have dynamically allocated instances: this table does not classify every instance of that type.

**Default: one implementation for common global state across all views.** Concurrent differing implementations require the same layouts, common lock/synchronization protocol and a proof that arbitrary interleavings preserve common invariants and source observable behavior. Stock admission of both variants, or correctness when run separately, does not establish that obligation. No such pair is proved here.

| BTF record with mutable global roots | Example source roots (all in raw JSON) | Nominal users inside / outside envelope |
| --- | --- | ---: |
| `` / ID54 | `__num_online_cpus`, `alloc_unknown_name.unknown_domains`, `deferred_trigger_count`, `entry_count`; … | 0 / 7 |
| `` / ID228 | `_totalram_pages`, `init_top_pgt`, `mg_floor`, `uevent_seqnum`; … | 0 / 0 |
| `` / ID257 | `trampoline_pgd_entry` | 4 / 12 |
| `` / ID447 | `ptr_key` | 1 / 6 |
| `` / ID1258 | `bm_pte` | 9 / 23 |
| `` / ID3314 | `irq_stat` | 0 / 0 |
| `` / ID4037 | `apic_maps` | 0 / 0 |
| `` / ID9129 | `node_states` | 4 / 3 |
| `` / ID12269 | `base_crng` | 0 / 0 |
| `` / ID12273 | `input_pool` | 0 / 0 |
| `__call_single_data` / ID24944 | `csd_data` | 14 / 7 |
| `acpi_bit_register_info` / ID29229 | `acpi_gbl_bit_register_info` | 1 / 0 |
| `acpi_generic_address` / ID30095 | `acpi_gbl_xpm1a_enable`, `acpi_gbl_xpm1a_status`, `acpi_gbl_xpm1b_enable`, `acpi_gbl_xpm1b_status` | 6 / 10 |
| `acpi_mutex_info` / ID30386 | `acpi_gbl_mutex_info` | 0 / 0 |
| `acpi_namespace_node` / ID30390 | `acpi_gbl_root_node` | 53 / 91 |
| `acpi_operand_object` / ID30534 | `acpi_gbl_global_lock_mutex`, `acpi_gbl_trace_method_object` | 59 / 59 |
| `acpi_parse_object` / ID30628 | `acpi_gbl_current_scope` | 27 / 24 |
| `acpi_table_facs` / ID31113 | `acpi_gbl_FACS` | 2 / 1 |
| `acpi_table_fadt` / ID31114 | `acpi_gbl_FADT` | 0 / 0 |
| `acpi_table_header` / ID31116 | `acpi_gbl_DSDT`, `acpi_gbl_original_dsdt_header` | 2 / 42 |
| `acpi_thread_state` / ID31207 | `acpi_gbl_current_walk_list` | 12 / 2 |
| `apic` / ID31953 | `apic` | 15 / 11 |
| `apic_override` / ID31983 | `__x86_apic_override` | 0 / 0 |
| `arch_hybrid_cpu_scale` / ID32076 | `arch_cpu_scale` | 0 / 0 |
| `async_domain` / ID32264 | `async_dfl_domain` | 4 / 1 |
| `atomic_notifier_head` / ID32364 | `panic_notifier_list`, `power_off_handler_list`, `restart_handler_list` | 4 / 1 |
| `backing_dev_info` / ID32463 | `noop_backing_dev_info` | 23 / 60 |
| `balance_callback` / ID32506 | `balance_push_callback`, `dl_pull_head`, `dl_push_head`, `rt_pull_head`; … | 0 / 2 |
| `batch_u64` / ID32534 | `batched_entropy_u64` | 1 / 1 |
| `blocking_notifier_head` / ID32705 | `oom_notify_list`, `power_off_prep_handler_list`, `restart_prep_handler_list`, `vmap_notify_list` | 3 / 3 |
| `boot_params` / ID32745 | `boot_params` | 0 / 0 |
| `call_function_data` / ID35464 | `cfd_data` | 1 / 2 |
| `callback_head` / ID35487 | `work_exited` | 5 / 93 |
| `callchain_cpus_entries` / ID35490 | `callchain_cpus_entries` | 1 / 2 |
| `cea_exception_stacks` / ID35570 | `cea_exception_stacks` | 0 / 2 |
| `change_member` / ID35595 | `change_point_list` | 0 / 0 |
| `clock_event_device` / ID35888 | `global_clock_event`, `i8253_clockevent`, `lapic_clockevent`, `lapic_events` | 28 / 29 |
| `clocksource` / ID35921 | `clocksource_hpet`, `curr_clocksource`, `suspend_clocksource`, `watchdog` | 14 / 40 |
| `context_tracking` / ID36323 | `context_tracking` | 2 / 4 |
| `cpu_dev` / ID36590 | `this_cpu` | 0 / 4 |
| `cpu_fbatches` / ID36605 | `cpu_fbatches` | 1 / 1 |
| `cpu_hw_events` / ID36616 | `cpu_hw_events` | 1 / 157 |
| `cpu_stop_work` / ID36716 | `push_work` | 2 / 3 |
| `cpu_stopper` / ID36717 | `cpu_stopper` | 2 / 9 |
| `cpuhp_cpu_state` / ID36867 | `cpuhp_state` | 0 / 21 |
| `cpuidle_device` / ID36927 | `cpuidle_devices` | 0 / 33 |
| `cpuidle_driver` / ID36932 | `cpuidle_curr_driver` | 1 / 28 |
| `cpuinfo_x86` / ID36998 | `boot_cpu_data`, `cpu_info` | 6 / 81 |
| `cpumask` / ID37000 | `__cpu_active_mask`, `__cpu_dying_mask`, `__cpu_online_mask`, `__cpu_possible_mask`; … | 20 / 96 |
| `crng` / ID37091 | `crngs` | 1 / 1 |
| `ctl_table_root` / ID37146 | `sysctl_table_root` | 2 / 6 |
| `cyc2ns` / ID37178 | `cyc2ns` | 0 / 3 |
| `delayed_work` / ID37426 | `delayed_fput_work`, `delayed_mntput_work` | 5 / 6 |
| `desc_ptr` / ID37470 | `idt_descr` | 0 / 9 |
| `device_attribute` / ID37747 | `dev_attr_dev`, `dev_attr_online`, `dev_attr_removable`, `dev_attr_state_synced`; … | 8 / 333 |
| `e820_entry` / ID38725 | `new_entries` | 0 / 3 |
| `e820_table` / ID38729 | `e820_table` | 2 / 12 |
| `file_system_type` / ID40565 | `file_systems`, `pipe_fs_type` | 8 / 18 |
| `files_stat_struct` / ID40629 | `files_stat` | 0 / 0 |
| `flush_tlb_info` / ID40819 | `flush_tlb_info` | 5 / 2 |
| `fpu` / ID41074 | `fpu_fpregs_owner_ctx` | 1 / 27 |
| `ftrace_ops` / ID41552 | `ftrace_list_end`, `ftrace_ops_list` | 1 / 84 |
| `gate_struct` / ID41845 | `idt_table` | 2 / 2 |
| `gdt_page` / ID41858 | `gdt_page` | 0 / 0 |
| `hlist_bl_head` / ID42494 | `in_lookup_hashtable` | 0 / 0 |
| `hlist_head` / ID42496 | `console_list`, `event_hash`, `inode_hashtable`, `irq_resend_list`; … | 6 / 15 |
| `housekeeping` / ID42527 | `housekeeping` | 0 / 0 |
| `hpet_lock` / ID42564 | `hpet` | 0 / 0 |
| `hrtimer_cpu_base` / ID42587 | `hrtimer_bases`, `migration_cpu_base` | 11 / 7 |
| `ida` / ID42922 | `mnt_group_ida`, `proc_inum_ida`, `unnamed_dev_ida` | 2 / 2 |
| `idr` / ID42949 | `worker_pool_idr` | 3 / 16 |
| `io_tlb_mem` / ID43970 | `io_tlb_default_mem` | 0 / 7 |
| `ioapic` / ID43975 | `ioapics` | 0 / 0 |
| `irq_chip` / ID44149 | `lapic_chip`, `no_irq_chip` | 19 / 69 |
| `irq_domain` / ID44194 | `irq_default_domain` | 12 / 49 |
| `irq_matrix` / ID44282 | `vector_matrix` | 21 / 39 |
| `irq_stack` / ID44342 | `hardirq_stack_ptr`, `irq_stack_backing_store` | 0 / 0 |
| `irq_work` / ID44358 | `bh_pool_irq_works`, `irq_work_NMI_resume`, `wake_up_klogd_work` | 7 / 26 |
| `irqaction` / ID44370 | `chained_action` | 6 / 34 |
| `kernel_stat` / ID44664 | `kstat` | 1 / 6 |
| `kernfs_global_locks` / ID44731 | `kernfs_locks` | 0 / 0 |
| `kernfs_node` / ID44755 | `sysfs_root_kn` | 42 / 62 |
| `kmem_cache` / ID44912 | `acpi_gbl_namespace_cache`, `acpi_gbl_operand_cache`, `acpi_gbl_ps_node_cache`, `acpi_gbl_ps_node_ext_cache`; … | 34 / 43 |
| `kobject` / ID45009 | `irq_kobj_base` | 58 / 161 |
| `kobject` / ID45010 | `sysfs_dev_char_kobj`, `virtual_device_parent.virtual_dir` | 66 / 214 |
| `kset` / ID45057 | `bus_kset`, `class_kset`, `devices_kset`, `swnode_kset` | 21 / 54 |
| `kthread_worker` / ID45187 | `pwq_release_worker`, `rcu_exp_gp_kworker` | 6 / 18 |
| `latch_tree_root` / ID45379 | `bpf_tree` | 1 / 0 |
| `legacy_pic` / ID45416 | `legacy_pic`, `null_legacy_pic` | 3 / 3 |
| `list_head` / ID45461 | `acpi_ioremaps`, `asym_cap_list`, `async_global_pending`, `bdi_list`; … | 232 / 952 |
| `list_lru` / ID45462 | `shadow_nodes` | 3 / 9 |
| `llist_head` / ID45486 | `call_single_queue`, `delayed_fput_list`, `delayed_mntput_list`, `lazy_list`; … | 0 / 4 |
| `machine_ops` / ID45681 | `machine_ops` | 0 / 0 |
| `maple_tree` / ID45745 | `sparse_irqs` | 20 / 25 |
| `memblock` / ID45990 | `memblock` | 0 / 0 |
| `memblock_region` / ID46043 | `memblock_memory_init_regions`, `memblock_reserved_init_regions` | 0 / 0 |
| `memblock_type` / ID46059 | `memblock_memory` | 10 / 6 |
| `mlock_fbatch` / ID46242 | `mlock_fbatch` | 0 / 0 |
| `mm_struct` / ID46274 | `text_poke_mm` | 24 / 86 |
| `mm_struct` / ID46275 | `init_mm` | 17 / 47 |
| `mnt_idmap` / ID46342 | `invalid_mnt_idmap`, `nop_mnt_idmap` | 19 / 113 |
| `mnt_namespace` / ID46348 | `emptied_ns` | 4 / 46 |
| `mpc_intsrc` / ID46488 | `mp_irqs` | 4 / 5 |
| `mutex` / ID46595 | `clocksource_mutex`, `deferred_probe_mutex`, `device_hotplug_lock`, `device_links_lock`; … | 10 / 23 |
| `nmi_desc` / ID46848 | `nmi_desc` | 0 / 0 |
| `nmiaction` / ID46866 | `register_stop_handler.smp_stop_nmi_callback_na` | 1 / 2 |
| `ns_tree_root` / ID47047 | `mnt_ns_tree`, `ns_unified_root` | 1 / 7 |
| `optimistic_spin_node` / ID47216 | `osq_node` | 2 / 18 |
| `pci_dev` / ID47647 | `cached_dev` | 0 / 43 |
| `pcpu_chunk` / ID47691 | `pcpu_first_chunk`, `pcpu_reserved_chunk` | 19 / 2 |
| `percpu_counter` / ID47991 | `nr_files`, `vm_committed_as` | 7 / 3 |
| `percpu_rw_semaphore` / ID48023 | `cpu_hotplug_lock` | 6 / 5 |
| `perf_callchain_entry` / ID48066 | `__empty_callchain` | 5 / 4 |
| `perf_cpu_context` / ID48078 | `perf_cpu_context` | 7 / 19 |
| `pglist_data` / ID48656 | `contig_page_data` | 13 / 29 |
| `pmu_event_list` / ID48968 | `pmu_sb_events` | 0 / 0 |
| `printk_buffers` / ID49672 | `panic_nbcon_pbufs`, `printk_shared_pbufs` | 2 / 0 |
| `printk_ringbuffer` / ID49701 | `prb` | 9 / 5 |
| `proc_dir_entry` / ID49764 | `proc_root`, `root_irq_dir` | 28 / 31 |
| `pt_regs` / ID50306 | `__irq_regs`, `__perf_regs`, `nmi_user_regs` | 31 / 934 |
| `qnode` / ID50500 | `qnodes` | 1 / 1 |
| `qspinlock` / ID50506 | `trace_cmdline_lock` | 1 / 5 |
| `radix_tree_preload` / ID50580 | `radix_tree_preloads` | 2 / 1 |
| `range` / ID50637 | `pfn_mapped` | 0 / 5 |
| `ratelimit_state` / ID50656 | `__vm_enough_memory._rs`, `d_splice_alias_ops._rs`, `memblock_alloc_range_nid._rs`, `memblock_find_in_range._rs`; … | 1 / 0 |
| `raw_spinlock` / ID50673 | `acpi_gbl_hardware_lock`, `clockevents_lock`, `console_owner_lock`, `global_asid_lock`; … | 9 / 3 |
| `rb_root` / ID50724 | `bdi_tree`, `free_vmap_area_root`, `uprobes_tree` | 5 / 4 |
| `rcu_data` / ID50921 | `rcu_data` | 17 / 36 |
| `rcu_state` / ID51079 | `rcu_state` | 3 / 6 |
| `real_mode_header` / ID51197 | `real_mode_header` | 14 / 17 |
| `req` / ID51453 | `requests` | 3 / 1 |
| `resource` / ID51531 | `adapter_rom_resources`, `extension_rom_resource`, `iomem_resource`, `ioport_resource`; … | 7 / 88 |
| `rhash_lock_head` / ID51603 | `rht_bucket_nested.rhnull` | 0 / 0 |
| `rnd_state` / ID51746 | `sched_rnd_state` | 1 / 2 |
| `rq` / ID51782 | `runqueues` | 173 / 123 |
| `rw_semaphore` / ID51885 | `bus_type_sem`, `namespace_sem` | 11 / 5 |
| `rwlock` / ID51888 | `file_systems_lock`, `proc_subdir_lock`, `resource_lock`, `uprobes_treelock` | 8 / 13 |
| `saved_cmdlines_buffer` / ID51930 | `savedcmd` | 1 / 8 |
| `sched_change_ctx` / ID52004 | `sched_change_ctx` | 2 / 2 |
| `sched_clock_data` / ID52011 | `sched_clock_data` | 0 / 0 |
| `sched_domain` / ID52039 | `sd_asym_cpucapacity`, `sd_llc` | 10 / 7 |
| `sched_domain_shared` / ID52044 | `sd_llc_shared` | 3 / 1 |
| `sched_domain_topology_level` / ID52046 | `sched_domain_topology`, `x86_topology` | 0 / 6 |
| `semaphore` / ID52187 | `console_sem` | 9 / 5 |
| `seqcount_raw_spinlock` / ID52273 | `jiffies_seq` | 0 / 0 |
| `seqlock` / ID52280 | `mount_lock`, `ns_tree_lock`, `rename_lock` | 0 / 0 |
| `simple_xattr_cache` / ID53193 | `pidfs_xa_cache` | 2 / 5 |
| `smp_ops` / ID53330 | `smp_ops` | 0 / 0 |
| `smp_text_poke_array` / ID53341 | `text_poke_array` | 0 / 0 |
| `spinlock` / ID53504 | `acpi_gbl_global_lock_pending_lock`, `acpi_gbl_gpe_lock`, `acpi_gbl_reference_count_lock`, `async_lock`; … | 2 / 11 |
| `srcu_struct` / ID53576 | `console_srcu`, `tracepoint_srcu` | 0 / 36 |
| `srcu_struct` / ID53577 | `device_links_srcu` | 0 / 32 |
| `ssb_state` / ID53598 | `ssb_state` | 1 / 2 |
| `static_call_key` / ID53710 | `__SCK__apic_call_eoi`, `__SCK__apic_call_icr_read`, `__SCK__apic_call_icr_write`, `__SCK__apic_call_native_eoi`; … | 1 / 1 |
| `static_key` / ID53721 | `perf_swevent_enabled` | 0 / 0 |
| `static_key_false` / ID53722 | `__sched_clock_stable`, `__use_tsc`, `apic_use_ipi_shorthand`, `arch_hybrid_cap_scale_key`; … | 0 / 0 |
| `swevent_htable` / ID53950 | `swevent_htable` | 0 / 4 |
| `sys_off_handler` / ID54091 | `platform_sys_off_handler` | 2 / 3 |
| `task_struct` / ID54422 | `console_owner`, `current_task`, `init_task`, `ksoftirqd`; … | 336 / 1440 |
| `task_struct` / ID54423 | `thread` | 276 / 1270 |
| `tasklet_head` / ID54456 | `tasklet_vec` | 1 / 1 |
| `tasklet_struct` / ID54462 | `resend_tasklet` | 2 / 19 |
| `text_poke_insn` / ID54526 | `text_gen_insn.insn` | 0 / 0 |
| `tick_device` / ID54703 | `tick_broadcast_device`, `tick_cpu_device` | 3 / 2 |
| `timer_base` / ID54779 | `timer_bases` | 7 / 5 |
| `timer_list` / ID54787 | `watchdog_timer` | 21 / 53 |
| `tk_data` / ID54832 | `timekeeper_data` | 0 / 0 |
| `tlb_state` / ID54866 | `cpu_tlbstate` | 3 / 1 |
| `tlb_state_shared` / ID54867 | `cpu_tlbstate_shared` | 0 / 0 |
| `trace_array` / ID54986 | `global_trace` | 10 / 270 |
| `trace_iterator` / ID56183 | `ftrace_dump_one.iter` | 18 / 287 |
| `tracepoint` / ID56702 | `__tracepoint_console`, `__tracepoint_contention_begin`, `__tracepoint_contention_end`, `__tracepoint_csd_function_entry`; … | 0 / 8 |
| `tracepoint` / ID56703 | `__tracepoint_alloc_vmap_area`, `__tracepoint_balance_dirty_pages`, `__tracepoint_bdi_dirty_ratelimit`, `__tracepoint_cap_capable`; … | 0 / 5 |
| `unwind_work` / ID57671 | `perf_unwind_work` | 1 / 13 |
| `update_util_data` / ID57736 | `cpufreq_update_util_data` | 0 / 6 |
| `user_namespace` / ID57988 | `init_user_ns` | 10 / 42 |
| `va_alignment` / ID58059 | `va_align` | 0 / 0 |
| `vector_cleanup` / ID58142 | `vector_cleanup` | 2 / 1 |
| `vfree_deferred` / ID58170 | `vfree_deferred` | 1 / 1 |
| `vfsmount` / ID58249 | `pipe_mnt` | 12 / 98 |
| `vm_area_struct` / ID58333 | `gate_vma` | 44 / 291 |
| `vmap_area` / ID58449 | `ne_fit_preload_node` | 15 / 14 |
| `vmap_block_queue` / ID58452 | `vmap_block_queue` | 3 / 2 |
| `vmap_node` / ID58457 | `vmap_nodes` | 8 / 8 |
| `wait_queue_head` / ID58661 | `async_done`, `bit_wait_table`, `folio_wait_table`, `log_wait`; … | 22 / 71 |
| `wb_domain` / ID58771 | `global_wb_domain` | 0 / 1 |
| `work_struct` / ID58826 | `cleanup_vm_area`, `deferred_probe_work`, `drain_vmap_work`, `pcpu_balance_work`; … | 28 / 150 |
| `workqueue_struct` / ID58856 | `async_wq`, `bdi_wq`, `device_link_wq`, `system_dfl_wq`; … | 15 / 35 |
| `x86_apic_ops` / ID58979 | `x86_apic_ops` | 0 / 0 |
| `x86_init_ops` / ID59040 | `x86_init` | 1 / 0 |
| `x86_platform_ops` / ID59081 | `x86_platform` | 0 / 0 |
| `x86_pmu` / ID59082 | `x86_pmu` | 0 / 2 |
| `x86_topology_system` / ID59151 | `x86_topo_system` | 0 / 1 |
| `xarray` / ID59183 | `mnt_id_xa` | 30 / 41 |

## Task and object binding sites

| Source binding | Actual slot/member | Target |
| --- | --- | --- |
| `sys_call_table` | 22 / `` | `__x64_sys_pipe` |
| `sys_call_table` | 293 / `` | `__x64_sys_pipe2` |
| `pipeanon_fops` | 5 / `read_iter` | `anon_pipe_read` |
| `pipeanon_fops` | 6 / `write_iter` | `anon_pipe_write` |
| `pipeanon_fops` | 9 / `poll` | `pipe_poll` |
| `pipeanon_fops` | 10 / `unlocked_ioctl` | `pipe_ioctl` |
| `pipeanon_fops` | 13 / `open` | `fifo_open` |
| `pipeanon_fops` | 15 / `release` | `pipe_release` |
| `pipeanon_fops` | 17 / `fasync` | `pipe_fasync` |
| `pipeanon_fops` | 22 / `splice_write` | `iter_file_splice_write` |
| `anon_pipe_buf_ops` | 1 / `release` | `anon_pipe_buf_release` |
| `anon_pipe_buf_ops` | 2 / `try_steal` | `anon_pipe_buf_try_steal` |
| `anon_pipe_buf_ops` | 3 / `get` | `generic_pipe_buf_get` |
| `pipefifo_fops` | 5 / `read_iter` | `fifo_pipe_read` |
| `pipefifo_fops` | 6 / `write_iter` | `fifo_pipe_write` |
| `pipefifo_fops` | 9 / `poll` | `pipe_poll` |
| `pipefifo_fops` | 10 / `unlocked_ioctl` | `pipe_ioctl` |
| `pipefifo_fops` | 13 / `open` | `fifo_open` |
| `pipefifo_fops` | 15 / `release` | `pipe_release` |
| `pipefifo_fops` | 17 / `fasync` | `pipe_fasync` |
| `pipefifo_fops` | 22 / `splice_write` | `iter_file_splice_write` |
| `default_pipe_buf_ops` | 1 / `release` | `generic_pipe_buf_release` |
| `default_pipe_buf_ops` | 2 / `try_steal` | `generic_pipe_buf_try_steal` |
| `default_pipe_buf_ops` | 3 / `get` | `generic_pipe_buf_get` |

The original syscall initializer has x86-64 slots **22→`__x64_sys_pipe`** and **293→`__x64_sys_pipe2`**. This proves those declared slots, not exhaustive hardware/task-entry dispatch. The generic switch scan also finds fcntl command cases 1031/1032 calling `pipe_fcntl`; these are command cases, not syscall numbers. Object use also involves read/write/poll/ioctl/splice and VFS callers, not just creation syscalls. Their task-entry graphs and object-bound implementations must both be admitted.

`file_init_path` stores a source-declared operation pointer in `file.f_op`; `create_pipe_files` supplies the inode operation binding above. `pipe_buffer.ops` is another code interface whose runtime target set and holders must be included. The census enumerates every nonempty callback slot in referenced tables; it does not implement their binding or resolve all dynamically supplied buffer operations. Inherited/passed descriptors retain their object implementation instead of being rebound to the receiving task. Wait/fasync and other registered effects retain the registering frame version, even when that frame operates on another view's object.

## Limits and next proof obligations

Missing bodies, indirect and assembly effects, integer/tagged addresses, memcpy/atomic publication, erased fields, union activity, dynamic registrations, all live objects and actual cross-view/taskless users remain unresolved. The allocator-family labels and nominal type-flow depth limit can miss other producers. Empty global/candidate lists cannot establish exclusive ownership. This is a partial original-IR inventory, not a complete runtime heap graph or automatic partition result. No compiler lowering or kernel code changes.

The first pilot needs both full admitted variants plus: task entry selection, object-owned operation domains, complete cross-view/registration drain, typed abstract-state migration, rollback preserving current progress and independent compiled handover. This census adds positive update obligations; it grants no function/subsystem/view-switch coverage. Existing headline admissions retain their private-fixture scope.

## Reproduction and raw data

Raw: `results/m2-pipe-views-20261007.tar.gz`: frozen member/entry selection and milestone, canonical input manifest, C++/BTF-helper snapshots, exact build/census commands, original structural JSON, summary and this report. All compressed payloads are individually read back and hash-compared before removing this lane's expanded output. Original linked IR/images stay canonical; the known persistent ELF discrepancy is not used for a fresh denominator.

```sh
python3 experiments/m2-busybox-set/pipe_views.py \
  --milestone-archive results/m2-byte-read-round-20261007.tar.gz \
  --out results/m2-pipe-views-recheck --publish
```

C++ reads LLVM objects and libbpf BTF records only; Python selects saved JSON inputs and reports results. Removed product-path Python generators remain absent. No KVM execution claim is made.
