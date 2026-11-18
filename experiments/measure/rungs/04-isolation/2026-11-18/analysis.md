# Kernel measurement

Path: build. Stage: verification.

Scope: Retained normal BPF_PROG_LOAD results; accepted definitions only. Failed/incomplete loads retain unknown execution/native status; no boot or live claim.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-verification-20261118T080708Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 31690 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | 248 |
| live_replaceable | unknown |
| native | unknown |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| pointer_provenance | 65 | 31 | R1 invalid mem access 'scalar' | blk_mq_dispatch_queue_requests; cpu_init_replace_early_idt; move_page_tables |
| offset_bounds | 35 | 19 | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | ptrace_set_debugreg; cpu_parse_topology; __vunmap_range_noflush |
| memory_bounds | 27 | 26 | R8 is ptr_list_head invalid negative access: off=-16 | spectre_v2_parse_cmdline; update_curr; remove_entity_load_avg |
| other | 17 | 6 | program of this type cannot use helper bpf_unspec#0 | validate_independent_components; tlb_table_flush; vmalloc_user_noprof |
| memory_alignment | 12 | 6 | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | special_mapping_fault; folio_get_anon_vma; copy_mm |
| stack | 3 | 3 | invalid read from stack R1 off=0 size=1 | event_enable_read; ext4_ext_map_blocks; native_kop_nop_size |
| program_context | 3 | 1 | program must be sleepable to call sleepable kfunc _copy_from_user | eventfd_write; security_getselfattr; lo_ioctl |
| call_structure | 3 | 3 | recursive call from __aafs_ns_rmdir() to __aafs_ns_rmdir() | __aafs_ns_rmdir; __seccomp_filter; nlmsg_parse_deprecated_strict.33971 |
| btf_prototype | 1 | 1 | arg#0 reference type('UNKNOWN (anon)') candidate matching error: -22 | bpf_iter_init_seq_net |
| register_initialization | 1 | 1 | R12 !read_ok | native_read_msr.34927 |

Recorded entries by tier: trusted 167 unknown 31275 verified 248.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 16 | __do_trace_contention_begin.12330; __do_trace_contention_begin.5666; __do_trace_contention_begin.5675 |
| loading | program of this type cannot use helper bpf_unspec#0 | 8 | __memcg_kmem_charge_page; get_memcg; mem_cgroup_sk_free |
| loading | R1 invalid mem access 'scalar' | 7 | __bpf_offload_dev_match; cpuhp_smt_disable; early_enable_events |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 4 | 7 | aa_replace_current_label; apparmor_ptrace_traceme; apparmor_sk_free_security |
| loading | R0 invalid mem access 'scalar' | 5 | kmalloc_nolock_noprof; m_next.16993; native_kop_external_identity |
| loading | R1 invalid mem access 'untrusted_ptr_or_null_' | 5 | aa_create_aafs; bpf_prog_offload_info_fill; inet_frag_pull_head |
| loading | scalar pointer offset -9223372036854775808 is not allowed | 5 | cgroup_iter_seq_stop; cpu_hotplug_disable_offlining; dma_pool_create_node |
| loading | R2 invalid mem access 'scalar' | 4 | __pi_startup_64_load_idt; folio_lruvec_lock; ovl_fh_to_dentry |
| loading | R1 invalid mem access 'mem_or_null' | 3 | __trace_bputs; rht_unlock.13221; skipn_spaces |
| loading | math between percpu_untrusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 3 | account_guest_time; kmem_cache_prefill_sheaf; perf_trace_tasklet |
| loading | math between rdonly_mem pointer and register with unbounded min value is not allowed | 3 | cpu_init_replace_early_idt; set_next_task_fair; wake_up_if_idle |
| loading | math between trusted_ptr_ pointer and register with unbounded min value is not allowed | 3 | __label_remove; free_pcppages_bulk; put_child |
| loading | program must be sleepable to call sleepable kfunc _copy_from_user | 3 | eventfd_write; lo_ioctl; security_getselfattr |
| loading | R0 invalid mem access 'rdonly_untrusted_mem_or_null' | 2 | __warn; apply_event_filter |
| loading | R12 invalid mem access 'scalar' | 2 | aa_compute_profile_mediates; accum_label_info |
| loading | R2 invalid mem access 'untrusted_ptr_or_null_' | 2 | move_page_tables; native_kop_percpu_field |
| loading | R3 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 2 | balance_push; switched_to_rt |
| loading | R4 invalid mem access 'scalar' | 2 | fib_select_path; ovl_check_origin_fh |
| loading | R5 invalid mem access 'mem_or_null' | 2 | native_kop_preserving_bytes; proc_dointvec |
| loading | R6 invalid mem access 'scalar' | 2 | mpage_read_folio; nexthops_dump |
| loading | R7 invalid mem access 'scalar' | 2 | ftrace_event_write; ovl_indexdir_cleanup |
| loading | R8 is ptr_list_head invalid negative access: off=-16 | 2 | audit_add_tree_rule; kill_rules |
| loading | math between trusted_ptr_ pointer and 8224014511697361600 is not allowed | 2 | bh_uptodate_or_lock; end_buffer_write_sync |
| loading | math between untrusted_ptr_or_null_ pointer and register with unbounded min value is not allowed | 2 | bpf_get_mem_cgroup; vmalloc_init |
| loading | R0 invalid mem access 'ptr_or_null_' | 1 | set_root.16454 |
| loading | R1 32-bit pointer arithmetic prohibited | 1 | nh_fill_res_bucket |
| loading | R1 invalid mem access 'trusted_ptr_or_null_' | 1 | fsnotify_add_mark_locked |
| loading | R1 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | migration_cpu_stop |
| loading | R1 is ptr_device invalid negative access: off=-176 | 1 | disk_discard_alignment_show |
| loading | R1 is ptr_hlist_head invalid variable offset: off=0, var_off=(0x0; 0x7fffffff8) | 1 | dev_map_hash_lookup_elem |
| loading | R1 is ptr_inode invalid negative access: off=-24 | 1 | ovl_dentry_get_redirect |
| loading | R1 is ptr_inode invalid negative access: off=-32 | 1 | ovl_dir_cache |
| loading | R1 is ptr_inode invalid negative access: off=-48 | 1 | proc_single_open.18518 |
| loading | R1 pointer arithmetic with >>= operator prohibited | 1 | ip_neigh_gw4.33270 |
| loading | R1 type=percpu_untrusted_ptr_or_null_ expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_ | 1 | blk_mq_dispatch_queue_requests |
| loading | R12 !read_ok | 1 | native_read_msr.34927 |
| loading | R12 invalid mem access 'trusted_ptr_or_null_' | 1 | memblock_add_range |
| loading | R12 is ptr_elf64_shdr invalid variable offset: off=24, var_off=(0x0; 0x3fffc0) | 1 | native_kop_rmw_recovery |
| loading | R2 is ptr_inode invalid negative access: off=-218 | 1 | ext4_ext_correct_indexes |
| loading | R2 is ptr_nlattr invalid variable offset: off=-1, var_off=(0x0; 0xffff) | 1 | fib_metrics_match |
| loading | R2 unbounded memory access, make sure to bounds check any such access | 1 | cpu_parse_topology |
| loading | R3 invalid mem access 'scalar' | 1 | aa_label_sk_perm |
| loading | R3 invalid mem access 'untrusted_ptr_or_null_' | 1 | unlink_file_vma_batch_add |
| loading | R3 is ptr_rule_generation invalid variable offset: off=32, var_off=(0x0; 0x7fffffff8) | 1 | ebpfos_rule_operations |
| loading | R3 unbounded memory access, make sure to bounds check any such access | 1 | find_lock_lowest_rq |
| loading | R4 is ptr_ invalid variable offset: off=0, var_off=(0x0; 0xff8) | 1 | __vunmap_range_noflush |
| loading | R4 is ptr_hlist_node invalid negative access: off=-40 | 1 | __fsnotify_recalc_mask |
| loading | R4 unbounded memory access, make sure to bounds check any such access | 1 | native_kop_scalar_stack |
| loading | R5 is ptr_xa_node invalid variable offset: off=48, var_off=(0x0; 0x1f8) | 1 | xas_next_entry.31006 |
| loading | R6 invalid mem access 'trusted_ptr_or_null_' | 1 | native_kop_select_cpu |
| loading | R6 is ptr_callback_head invalid negative access: off=-8 | 1 | ext4_destroy_system_zone |
| loading | R6 is ptr_elf64_shdr invalid variable offset: off=4, var_off=(0x0; 0x3fffffffc0) | 1 | native_kop_preserving_alternatives |
| loading | R6 is ptr_list_head invalid negative access: off=-16 | 1 | __aa_lookupn_ns |
| loading | R6 is ptr_list_head invalid negative access: off=-8 | 1 | netns_bpf_pernet_pre_exit |
| loading | R6 is ptr_sched_entity invalid negative access: off=-108 | 1 | update_curr |
| loading | R6 is ptr_task_struct invalid variable offset: off=2432, var_off=(0x0; 0x7fffffff8) | 1 | ptrace_set_debugreg |
| loading | R7 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | rt_cpu_seq_start |
| loading | R7 is ptr_inode invalid negative access: off=-48 | 1 | seq_open_net |
| loading | R7 is ptr_list_head invalid negative access: off=-104 | 1 | rt_flush_dev |
| loading | R8 invalid mem access 'scalar' | 1 | aa_get_newest_profile.23478 |
| loading | R8 is ptr_sched_dl_entity invalid negative access: off=-412 | 1 | task_non_contending |
| loading | R9 invalid mem access 'scalar' | 1 | move_vma |
| loading | R9 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) | 1 | cpuhp_kick_ap |
| loading | access beyond struct cgroup_subsys_state at off 212 size 4 | 1 | mem_cgroup_private_id_get_online |
| loading | access beyond struct list_head at off 32 size 4 | 1 | mb_cache_shrink |
| loading | access beyond struct list_head at off 40 size 8 | 1 | __next_ns |
| loading | arg#0 reference type('UNKNOWN (anon)') candidate matching error: -22 | 1 | bpf_iter_init_seq_net |
| loading | invalid access to memory, mem_size=0 off=0 size=8 | 1 | __fsnotify_parent |
| loading | invalid access to memory, mem_size=0 off=8 size=8 | 1 | fsnotify_handle_inode_event |
| loading | invalid access to memory, mem_size=1 off=1 size=1 | 1 | spectre_v2_parse_cmdline |
| loading | invalid access to memory, mem_size=1 off=6 size=1 | 1 | __trace_find_cmdline |
| loading | invalid access to memory, mem_size=256 off=-108 size=4 | 1 | remove_entity_load_avg |
| loading | invalid access to memory, mem_size=528 off=-144 size=8 | 1 | ext4_inode_journal_mode |
| loading | invalid access to memory, mem_size=6 off=-8 size=8 | 1 | fib_trie_seq_show |
| loading | invalid access to memory, mem_size=8 off=24 size=8 | 1 | verify_table_headers |
| loading | invalid access to memory, mem_size=8 off=8 size=8 | 1 | ip_tunnel_netlink_parms |
| loading | invalid func unknown#1072 | 1 | clear_pfnblock_bit |
| loading | invalid func unknown#1168 | 1 | __pi___startup_64 |
| loading | invalid func unknown#584 | 1 | __pi_startup_64_setup_gdt_idt |
| loading | invalid read from stack R1 off=0 size=1 | 1 | event_enable_read |
| loading | invalid read from stack R2 off=0 size=1 | 1 | native_kop_nop_size |
| loading | invalid size of register spill | 1 | ext4_ext_map_blocks |
| loading | math between mem_or_null pointer and register with unbounded min value is not allowed | 1 | ksize |
| loading | math between percpu_ptr_or_null_ pointer and register with unbounded min value is not allowed | 1 | fsnotify_prepare_user_wait |
| loading | math between untrusted_ptr_ pointer and register with unbounded min value is not allowed | 1 | ___kmalloc_large_node |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+0 size 8 | 1 | ext4_update_super.20025 |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+112 size 4 | 1 | copy_mm |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+52 size 4 | 1 | special_mapping_fault |
| loading | misaligned access off (0x0; 0xffffffffffffffff)+60 size 4 | 1 | fib_notify |
| loading | misaligned access off 0+39 size 4 | 1 | folio_get_anon_vma |
| loading | recursive call from __aafs_ns_rmdir() to __aafs_ns_rmdir() | 1 | __aafs_ns_rmdir |
| loading | recursive call from __nla_validate_parse() to __nla_validate_parse() | 1 | nlmsg_parse_deprecated_strict.33971 |
| loading | recursive call from __seccomp_filter() to __seccomp_filter() | 1 | __seccomp_filter |
| loading | same insn cannot be used with different pointers | 1 | security_add_hooks |
| loading | value -2147483648 makes trusted_ptr_ pointer be out of bounds | 1 | memcg_page_state |
| loading | value -2147483648 makes untrusted_ptr_ pointer be out of bounds | 1 | native_kop_uaccess_recovery |
| loading | value -51539607552 makes untrusted_ptr_or_null_ pointer be out of bounds | 1 | __next_mem_range |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| compilation | missing_current_compile_receipt | 172 | __begin_current_label_crit_section.23295; __do_trace_consume_skb.31355; __do_trace_contention_begin.12330 |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

Census evidence (VERIFIED, 2026-11-18): this row is the **stale-default run**, kept
because it really ran. `make verified-measurement` defaults `CENSUS` to
`$(lastword $(sort $(wildcard $(RAW)/verified-census-*/entries.csv)))`, and
`verified-census-fa4-20261116` sorts last, so the first invocation published
that census (`verified-census-fa4-20261116`, a 16,690-definition `fa4` plan)
instead of the current one: 31,690 definitions, 248 verified. Every later
invocation of the same command names `CENSUS=` explicitly. The 248 is that
plan's own verdict count, not a regression; the current numbers are the
`2026-11-18-02` (census 950, 21,369) and `2026-11-18-03` (census 934, 20,463)
rows published from the same command.
