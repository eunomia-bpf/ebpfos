# Targets without a live entry in the Native image, check of 2026-12-01

Kernel c6426300d8 and the Native image are unchanged. `runtime/link/live_entries.py` looks, for every text target of a package, for a call, jump, address load or data pointer into the target's out-of-line body from outside that body (native.vmlinux of the edit-loop tree, host only, no guest). Targets were read from the `--function`, `--also-function` and `--entry-function` arguments of every prepare script under experiments/usecases and from every committed entries.json(.gz) (text targets): 88 package folders, 444 distinct targets. 83 targets have no live entry; the compiler's inline records (linked-ir.opt.yaml) name the holder where one is recorded (marked with the holders, empty when the function has no out-of-line body or no record).

The haproxy package (haproxy-tcp-20261130) has one such target: ebpfos_ptview_mm_retain, inlined into ebpfos_rule_bind_view. Its parser target tcp_bpf_recvmsg_parser has a live reference.

## experiments/usecases/cross-component-policies-20261124 (8)

- bio_init: inlined into blkdev_direct_IO, blkdev_fsync, blkdev_issue_flush, ext4_sync_file, ext4_sync_fs, iomap_bio_read_folio_range_sync, jbd2_cleanup_journal_tail, jbd2_journal_commit_transaction, jbd2_journal_flush, jbd2_journal_recover
- bio_reset: no out-of-line body or no record
- bio_reuse: no out-of-line body or no record
- bio_uninit: no out-of-line body or no record
- blk_steal_bios: no out-of-line body or no record
- get_zeroed_page_noprof: inlined into aa_write_access, spp_getpage, uart_startup
- skb_morph: inlined into inet_frag_reasm_prepare
- vmalloc_noprof: inlined into bpf_prog_calc_tag, kernel_read_file, xstateregs_set

## experiments/usecases/parallel-directory-20261124 (72)

- __aa_bump_ns_revision: inlined into aa_remove_profiles, aa_replace_profiles
- __audit_bprm: inlined into bprm_execve
- __audit_fd_pair: inlined into __do_pipe_flags, __sys_socketpair
- __audit_file: inlined into file_getxattr, file_setxattr, path_listxattrat, path_removexattrat, vfs_fchmod, vfs_fchown
- __audit_ipc_set_perm: inlined into ipcctl_obtain_check
- __audit_log_capset: inlined into __x64_sys_capset
- __audit_mmap_fd: inlined into ksys_mmap_pgoff
- __audit_mq_getsetattr: no out-of-line body or no record
- __audit_mq_notify: no out-of-line body or no record
- __audit_mq_open: no out-of-line body or no record
- __audit_mq_sendrecv: no out-of-line body or no record
- __audit_ntp_log: inlined into do_adjtimex
- __audit_openat2_how: inlined into __x64_sys_openat2
- __audit_socketcall: no out-of-line body or no record
- __audit_tk_injoffset: inlined into do_adjtimex, do_settimeofday64
- __audit_uring_entry: no out-of-line body or no record
- __fsnotify_mntns_delete: inlined into mnt_ns_release
- __fsnotify_vfsmount_delete: inlined into cleanup_mnt
- audit_killed_trees: inlined into audit_tree_freeing_mark
- build_open_how: no out-of-line body or no record
- complete_getname: no out-of-line body or no record
- d_alloc_pseudo: inlined into alloc_file_pseudo, alloc_file_pseudo_noaccount
- d_ancestor: no out-of-line body or no record
- delayed_getname: no out-of-line body or no record
- delayed_getname_uflags: no out-of-line body or no record
- dismiss_delayed_filename: no out-of-line body or no record
- emergency_thaw_all: no out-of-line body or no record
- ext4_initialize_dirent_tail: no out-of-line body or no record
- filesystems_freeze: no out-of-line body or no record
- filesystems_thaw: no out-of-line body or no record
- fsnotify_compare_groups: inlined into fsnotify
- fsnotify_finish_user_wait: no out-of-line body or no record
- fsnotify_next_mark: no out-of-line body or no record
- fsnotify_pre_content: no out-of-line body or no record
- fsnotify_prepare_user_wait: no out-of-line body or no record
- getname_flags: inlined into __x64_sys_chdir, __x64_sys_chroot, __x64_sys_execve, __x64_sys_file_getattr, __x64_sys_fsconfig, __x64_sys_fspick, __x64_sys_move_mount, __x64_sys_statx, do_readlinkat, do_sys_openat2, getname_maybe_null, ksys_truncate, path_getxattrat, path_listxattrat, path_removexattrat, path_setxattrat, user_statfs, vfs_fstatat
- getname_uflags: inlined into __x64_sys_execveat, __x64_sys_mount_setattr, do_faccessat, do_fchmodat, do_fchownat, do_utimes, vfs_open_tree
- inode_lru_list_add: inlined into __remove_mapping, clear_shadow_entries, delete_from_page_cache_batch, filemap_remove_folio, folio_unmap_invalidate, inode_sync_complete, shadow_lru_isolate, truncate_folio_batch_exceptionals
- is_empty_dir_inode: inlined into mount_too_revealing
- iterate_supers: inlined into do_sync_work, drop_caches_sysctl_handler, ksys_sync
- kernfs_break_active_protection: inlined into cgroup1_rename, cgroup_kn_lock_live, sysfs_break_active_protection
- kernfs_get_active: inlined into kernfs_fop_llseek, kernfs_fop_mmap, kernfs_fop_open, kernfs_fop_poll, kernfs_fop_read_iter, kernfs_fop_write_iter, kernfs_seq_start, kernfs_vma_access, kernfs_vma_fault, kernfs_vma_open, kernfs_vma_page_mkwrite
- kernfs_node_from_dentry: inlined into css_tryget_online_from_dir
- kernfs_root_flags: no out-of-line body or no record
- kernfs_root_to_node: inlined into cgroup1_reconfigure, cgroup1_show_options, cgroup_kill_sb, cgroup_setup_root, cgroup_show_path
- kernfs_unbreak_active_protection: inlined into cgroup1_rename, cgroup_kn_unlock, sysfs_unbreak_active_protection
- may_open_dev: inlined into lookup_bdev
- ovl_cache_free: inlined into ovl_do_remove, ovl_rename
- ovl_check_d_type_supported: inlined into ovl_get_workdir
- ovl_check_fb_len: inlined into ovl_fh_to_dentry
- ovl_tempname: inlined into ovl_get_workdir
- pid_update_inode: inlined into proc_ns_instantiate
- pr_cont_kernfs_name: no out-of-line body or no record
- proc_flush_pid: inlined into release_task
- proc_sys_poll_notify: inlined into proc_do_uts_string, uts_proc_notify
- put_super: no out-of-line body or no record
- putname_to_delayed: no out-of-line body or no record
- retire_sysctl_set: inlined into register_pidns_sysctls, retire_ipc_sysctls, retire_userns_sysctls, setup_ipc_sysctls, setup_userns_sysctls, sysctl_net_exit, unregister_pidns_sysctls
- setup_sysctl_set: inlined into register_pidns_sysctls, setup_ipc_sysctls, setup_userns_sysctls, sysctl_net_init
- shmem_charge: no out-of-line body or no record
- shmem_swap_usage: no out-of-line body or no record
- shmem_uncharge: no out-of-line body or no record
- shmem_unuse: no out-of-line body or no record
- simple_offset_init: inlined into shmem_get_inode
- start_dirop: inlined into simple_start_creating
- sysctl_is_alias: no out-of-line body or no record
- tgid_pidfd_to_pid: inlined into __x64_sys_pidfd_send_signal
- tracefs_end_creating: inlined into eventfs_create_events_dir
- tracefs_failed_creating: inlined into eventfs_create_events_dir
- tracefs_initialized: inlined into tracing_init_dentry
- vma_is_anon_shmem: inlined into madvise_vma_behavior
- vma_is_shmem: inlined into __x64_sys_mremap

## experiments/usecases/uc1-specialized (1)

- ebpfos_ptview_mm_retain: inlined into ebpfos_rule_bind_view

## experiments/usecases/update-stream-20261124 (2)

- ext4_fc_destroy_dentry_cache: no out-of-line body or no record
- ext4_fc_init_inode: inlined into __ext4_iget, ext4_alloc_inode, init_once.20843
