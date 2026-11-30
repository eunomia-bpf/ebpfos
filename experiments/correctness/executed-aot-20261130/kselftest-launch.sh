/bin/busybox cat /proc/meminfo > /output/meminfo-before-apps
( echo 1 > /proc/sys/kernel/bpf_stats_enabled ) 2>/output/bpf-stats-enable.stderr
echo $? > /output/bpf-stats-enable.rc
PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 /measure-observations.py --guest-bpf-stats --definitions /definition-programs.json --stop-file /output/program-counts-stop > /output/program-counts.jsonl 2>/output/program-counts.stderr &
stats_pid=$!
/bin/busybox cat /proc/stat > /output/contention-start.stat
echo CASE_APPLICATIONS_START > /dev/console
exec 2>/output/controller.stderr
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp /dev/shm
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox mount -t tmpfs none /dev/shm
cd /tmp
echo CASE_CORRECTNESS_START > /dev/console
/bin/busybox timeout 40 /kst/clone3__clone3 > /output/clone3__clone3.out 2>&1; echo $? > /output/clone3__clone3.rc
/bin/busybox timeout 40 /kst/clone3__clone3_cap_checkpoint_restore > /output/clone3__clone3_cap_checkpoint_restore.out 2>&1; echo $? > /output/clone3__clone3_cap_checkpoint_restore.rc
/bin/busybox timeout 40 /kst/clone3__clone3_clear_sighand > /output/clone3__clone3_clear_sighand.out 2>&1; echo $? > /output/clone3__clone3_clear_sighand.rc
/bin/busybox timeout 40 /kst/clone3__clone3_set_tid > /output/clone3__clone3_set_tid.out 2>&1; echo $? > /output/clone3__clone3_set_tid.rc
/bin/busybox timeout 40 /kst/core__close_range_test > /output/core__close_range_test.out 2>&1; echo $? > /output/core__close_range_test.rc
/bin/busybox timeout 40 /kst/core__unshare_test > /output/core__unshare_test.out 2>&1; echo $? > /output/core__unshare_test.rc
/bin/busybox timeout 40 /kst/exec__check-exec > /output/exec__check-exec.out 2>&1; echo $? > /output/exec__check-exec.rc
/bin/busybox timeout 40 /kst/exec__execveat > /output/exec__execveat.out 2>&1; echo $? > /output/exec__execveat.rc
/bin/busybox timeout 40 /kst/exec__false > /output/exec__false.out 2>&1; echo $? > /output/exec__false.rc
/bin/busybox timeout 40 /kst/exec__inc > /output/exec__inc.out 2>&1; echo $? > /output/exec__inc.rc
/bin/busybox timeout 40 /kst/exec__load_address.0x1000 > /output/exec__load_address.0x1000.out 2>&1; echo $? > /output/exec__load_address.0x1000.rc
/bin/busybox timeout 40 /kst/exec__load_address.0x1000000 > /output/exec__load_address.0x1000000.out 2>&1; echo $? > /output/exec__load_address.0x1000000.rc
/bin/busybox timeout 40 /kst/exec__load_address.0x200000 > /output/exec__load_address.0x200000.out 2>&1; echo $? > /output/exec__load_address.0x200000.rc
/bin/busybox timeout 40 /kst/exec__non-regular > /output/exec__non-regular.out 2>&1; echo $? > /output/exec__non-regular.rc
/bin/busybox timeout 40 /kst/exec__null-argv > /output/exec__null-argv.out 2>&1; echo $? > /output/exec__null-argv.rc
/bin/busybox timeout 40 /kst/exec__recursion-depth > /output/exec__recursion-depth.out 2>&1; echo $? > /output/exec__recursion-depth.rc
/bin/busybox timeout 40 /kst/exec__set-exec > /output/exec__set-exec.out 2>&1; echo $? > /output/exec__set-exec.rc
/bin/busybox timeout 40 /kst/filelock__ofdlocks > /output/filelock__ofdlocks.out 2>&1; echo $? > /output/filelock__ofdlocks.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_numa > /output/futex__functional__futex_numa.out 2>&1; echo $? > /output/futex__functional__futex_numa.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_numa_mpol > /output/futex__functional__futex_numa_mpol.out 2>&1; echo $? > /output/futex__functional__futex_numa_mpol.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_priv_hash > /output/futex__functional__futex_priv_hash.out 2>&1; echo $? > /output/futex__functional__futex_priv_hash.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_requeue > /output/futex__functional__futex_requeue.out 2>&1; echo $? > /output/futex__functional__futex_requeue.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_requeue_pi > /output/futex__functional__futex_requeue_pi.out 2>&1; echo $? > /output/futex__functional__futex_requeue_pi.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_requeue_pi_mismatched_ops > /output/futex__functional__futex_requeue_pi_mismatched_ops.out 2>&1; echo $? > /output/futex__functional__futex_requeue_pi_mismatched_ops.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_requeue_pi_signal_restart > /output/futex__functional__futex_requeue_pi_signal_restart.out 2>&1; echo $? > /output/futex__functional__futex_requeue_pi_signal_restart.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_wait > /output/futex__functional__futex_wait.out 2>&1; echo $? > /output/futex__functional__futex_wait.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_wait_private_mapped_file > /output/futex__functional__futex_wait_private_mapped_file.out 2>&1; echo $? > /output/futex__functional__futex_wait_private_mapped_file.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_wait_timeout > /output/futex__functional__futex_wait_timeout.out 2>&1; echo $? > /output/futex__functional__futex_wait_timeout.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_wait_uninitialized_heap > /output/futex__functional__futex_wait_uninitialized_heap.out 2>&1; echo $? > /output/futex__functional__futex_wait_uninitialized_heap.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_wait_wouldblock > /output/futex__functional__futex_wait_wouldblock.out 2>&1; echo $? > /output/futex__functional__futex_wait_wouldblock.rc
/bin/busybox timeout 40 /kst/futex__functional__futex_waitv > /output/futex__functional__futex_waitv.out 2>&1; echo $? > /output/futex__functional__futex_waitv.rc
/bin/busybox timeout 40 /kst/futex__functional__robust_list > /output/futex__functional__robust_list.out 2>&1; echo $? > /output/futex__functional__robust_list.rc
/bin/busybox timeout 40 /kst/ipc__msgque > /output/ipc__msgque.out 2>&1; echo $? > /output/ipc__msgque.rc
/bin/busybox timeout 40 /kst/kcmp__kcmp_test > /output/kcmp__kcmp_test.out 2>&1; echo $? > /output/kcmp__kcmp_test.rc
/bin/busybox timeout 40 /kst/landlock__audit_test > /output/landlock__audit_test.out 2>&1; echo $? > /output/landlock__audit_test.rc
/bin/busybox timeout 40 /kst/landlock__base_test > /output/landlock__base_test.out 2>&1; echo $? > /output/landlock__base_test.rc
/bin/busybox timeout 40 /kst/landlock__fs_bench > /output/landlock__fs_bench.out 2>&1; echo $? > /output/landlock__fs_bench.rc
/bin/busybox timeout 40 /kst/landlock__fs_test > /output/landlock__fs_test.out 2>&1; echo $? > /output/landlock__fs_test.rc
/bin/busybox timeout 40 /kst/landlock__net_test > /output/landlock__net_test.out 2>&1; echo $? > /output/landlock__net_test.rc
/bin/busybox timeout 40 /kst/landlock__ptrace_test > /output/landlock__ptrace_test.out 2>&1; echo $? > /output/landlock__ptrace_test.rc
/bin/busybox timeout 40 /kst/landlock__sandbox-and-launch > /output/landlock__sandbox-and-launch.out 2>&1; echo $? > /output/landlock__sandbox-and-launch.rc
/bin/busybox timeout 40 /kst/landlock__scoped_abstract_unix_test > /output/landlock__scoped_abstract_unix_test.out 2>&1; echo $? > /output/landlock__scoped_abstract_unix_test.rc
/bin/busybox timeout 40 /kst/landlock__scoped_signal_test > /output/landlock__scoped_signal_test.out 2>&1; echo $? > /output/landlock__scoped_signal_test.rc
/bin/busybox timeout 40 /kst/landlock__scoped_test > /output/landlock__scoped_test.out 2>&1; echo $? > /output/landlock__scoped_test.rc
/bin/busybox timeout 40 /kst/landlock__true > /output/landlock__true.out 2>&1; echo $? > /output/landlock__true.rc
/bin/busybox timeout 40 /kst/landlock__tsync_test > /output/landlock__tsync_test.out 2>&1; echo $? > /output/landlock__tsync_test.rc
/bin/busybox timeout 40 /kst/landlock__wait-pipe > /output/landlock__wait-pipe.out 2>&1; echo $? > /output/landlock__wait-pipe.rc
/bin/busybox timeout 40 /kst/landlock__wait-pipe-sandbox > /output/landlock__wait-pipe-sandbox.out 2>&1; echo $? > /output/landlock__wait-pipe-sandbox.rc
/bin/busybox timeout 40 /kst/membarrier__membarrier_test_multi_thread > /output/membarrier__membarrier_test_multi_thread.out 2>&1; echo $? > /output/membarrier__membarrier_test_multi_thread.rc
/bin/busybox timeout 40 /kst/membarrier__membarrier_test_single_thread > /output/membarrier__membarrier_test_single_thread.out 2>&1; echo $? > /output/membarrier__membarrier_test_single_thread.rc
/bin/busybox timeout 40 /kst/memfd__fuse_test > /output/memfd__fuse_test.out 2>&1; echo $? > /output/memfd__fuse_test.rc
/bin/busybox timeout 40 /kst/memfd__memfd_test > /output/memfd__memfd_test.out 2>&1; echo $? > /output/memfd__memfd_test.rc
/bin/busybox timeout 40 /kst/mincore__mincore_selftest > /output/mincore__mincore_selftest.out 2>&1; echo $? > /output/mincore__mincore_selftest.rc
/bin/busybox timeout 40 /kst/mount__nosymfollow-test > /output/mount__nosymfollow-test.out 2>&1; echo $? > /output/mount__nosymfollow-test.rc
/bin/busybox timeout 40 /kst/mount__unprivileged-remount-test > /output/mount__unprivileged-remount-test.out 2>&1; echo $? > /output/mount__unprivileged-remount-test.rc
/bin/busybox timeout 40 /kst/mseal_system_mappings__sysmap_is_sealed > /output/mseal_system_mappings__sysmap_is_sealed.out 2>&1; echo $? > /output/mseal_system_mappings__sysmap_is_sealed.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_autoreap_test > /output/pidfd__pidfd_autoreap_test.out 2>&1; echo $? > /output/pidfd__pidfd_autoreap_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_bind_mount > /output/pidfd__pidfd_bind_mount.out 2>&1; echo $? > /output/pidfd__pidfd_bind_mount.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_exec_helper > /output/pidfd__pidfd_exec_helper.out 2>&1; echo $? > /output/pidfd__pidfd_exec_helper.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_fdinfo_test > /output/pidfd__pidfd_fdinfo_test.out 2>&1; echo $? > /output/pidfd__pidfd_fdinfo_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_file_handle_test > /output/pidfd__pidfd_file_handle_test.out 2>&1; echo $? > /output/pidfd__pidfd_file_handle_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_getfd_test > /output/pidfd__pidfd_getfd_test.out 2>&1; echo $? > /output/pidfd__pidfd_getfd_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_info_test > /output/pidfd__pidfd_info_test.out 2>&1; echo $? > /output/pidfd__pidfd_info_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_open_test > /output/pidfd__pidfd_open_test.out 2>&1; echo $? > /output/pidfd__pidfd_open_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_poll_test > /output/pidfd__pidfd_poll_test.out 2>&1; echo $? > /output/pidfd__pidfd_poll_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_setattr_test > /output/pidfd__pidfd_setattr_test.out 2>&1; echo $? > /output/pidfd__pidfd_setattr_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_setns_test > /output/pidfd__pidfd_setns_test.out 2>&1; echo $? > /output/pidfd__pidfd_setns_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_test > /output/pidfd__pidfd_test.out 2>&1; echo $? > /output/pidfd__pidfd_test.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_wait > /output/pidfd__pidfd_wait.out 2>&1; echo $? > /output/pidfd__pidfd_wait.rc
/bin/busybox timeout 40 /kst/pidfd__pidfd_xattr_test > /output/pidfd__pidfd_xattr_test.out 2>&1; echo $? > /output/pidfd__pidfd_xattr_test.rc
/bin/busybox timeout 40 /kst/ptrace__get_set_sud > /output/ptrace__get_set_sud.out 2>&1; echo $? > /output/ptrace__get_set_sud.rc
/bin/busybox timeout 40 /kst/ptrace__get_syscall_info > /output/ptrace__get_syscall_info.out 2>&1; echo $? > /output/ptrace__get_syscall_info.rc
/bin/busybox timeout 40 /kst/ptrace__peeksiginfo > /output/ptrace__peeksiginfo.out 2>&1; echo $? > /output/ptrace__peeksiginfo.rc
/bin/busybox timeout 40 /kst/ptrace__set_syscall_info > /output/ptrace__set_syscall_info.out 2>&1; echo $? > /output/ptrace__set_syscall_info.rc
/bin/busybox timeout 40 /kst/ptrace__vmaccess > /output/ptrace__vmaccess.out 2>&1; echo $? > /output/ptrace__vmaccess.rc
/bin/busybox timeout 40 /kst/rlimits__rlimits-per-userns > /output/rlimits__rlimits-per-userns.out 2>&1; echo $? > /output/rlimits__rlimits-per-userns.rc
/bin/busybox timeout 40 /kst/signal__mangle_uc_sigmask > /output/signal__mangle_uc_sigmask.out 2>&1; echo $? > /output/signal__mangle_uc_sigmask.rc
/bin/busybox timeout 40 /kst/signal__sas > /output/signal__sas.out 2>&1; echo $? > /output/signal__sas.rc
/bin/busybox timeout 40 /kst/sync__sync_test > /output/sync__sync_test.out 2>&1; echo $? > /output/sync__sync_test.rc
/bin/busybox timeout 40 /kst/syscall_user_dispatch__sud_benchmark > /output/syscall_user_dispatch__sud_benchmark.out 2>&1; echo $? > /output/syscall_user_dispatch__sud_benchmark.rc
/bin/busybox timeout 40 /kst/syscall_user_dispatch__sud_test > /output/syscall_user_dispatch__sud_test.out 2>&1; echo $? > /output/syscall_user_dispatch__sud_test.rc
/bin/busybox timeout 40 /kst/timers__adjtick > /output/timers__adjtick.out 2>&1; echo $? > /output/timers__adjtick.rc
/bin/busybox timeout 40 /kst/timers__alarmtimer-suspend > /output/timers__alarmtimer-suspend.out 2>&1; echo $? > /output/timers__alarmtimer-suspend.rc
/bin/busybox timeout 40 /kst/timers__change_skew > /output/timers__change_skew.out 2>&1; echo $? > /output/timers__change_skew.rc
/bin/busybox timeout 40 /kst/timers__clocksource-switch > /output/timers__clocksource-switch.out 2>&1; echo $? > /output/timers__clocksource-switch.rc
/bin/busybox timeout 40 /kst/timers__freq-step > /output/timers__freq-step.out 2>&1; echo $? > /output/timers__freq-step.rc
/bin/busybox timeout 40 /kst/timers__inconsistency-check > /output/timers__inconsistency-check.out 2>&1; echo $? > /output/timers__inconsistency-check.rc
/bin/busybox timeout 40 /kst/timers__leap-a-day > /output/timers__leap-a-day.out 2>&1; echo $? > /output/timers__leap-a-day.rc
/bin/busybox timeout 40 /kst/timers__leapcrash > /output/timers__leapcrash.out 2>&1; echo $? > /output/timers__leapcrash.rc
/bin/busybox timeout 40 /kst/timers__mqueue-lat > /output/timers__mqueue-lat.out 2>&1; echo $? > /output/timers__mqueue-lat.rc
/bin/busybox timeout 40 /kst/timers__nanosleep > /output/timers__nanosleep.out 2>&1; echo $? > /output/timers__nanosleep.rc
/bin/busybox timeout 40 /kst/timers__nsleep-lat > /output/timers__nsleep-lat.out 2>&1; echo $? > /output/timers__nsleep-lat.rc
/bin/busybox timeout 40 /kst/timers__posix_timers > /output/timers__posix_timers.out 2>&1; echo $? > /output/timers__posix_timers.rc
/bin/busybox timeout 40 /kst/timers__raw_skew > /output/timers__raw_skew.out 2>&1; echo $? > /output/timers__raw_skew.rc
/bin/busybox timeout 40 /kst/timers__rtcpie > /output/timers__rtcpie.out 2>&1; echo $? > /output/timers__rtcpie.rc
/bin/busybox timeout 40 /kst/timers__set-2038 > /output/timers__set-2038.out 2>&1; echo $? > /output/timers__set-2038.rc
/bin/busybox timeout 40 /kst/timers__set-tai > /output/timers__set-tai.out 2>&1; echo $? > /output/timers__set-tai.rc
/bin/busybox timeout 40 /kst/timers__set-timer-lat > /output/timers__set-timer-lat.out 2>&1; echo $? > /output/timers__set-timer-lat.rc
/bin/busybox timeout 40 /kst/timers__set-tz > /output/timers__set-tz.out 2>&1; echo $? > /output/timers__set-tz.rc
/bin/busybox timeout 40 /kst/timers__skew_consistency > /output/timers__skew_consistency.out 2>&1; echo $? > /output/timers__skew_consistency.rc
/bin/busybox timeout 40 /kst/timers__threadtest > /output/timers__threadtest.out 2>&1; echo $? > /output/timers__threadtest.rc
/bin/busybox timeout 40 /kst/x86__amx_64 > /output/x86__amx_64.out 2>&1; echo $? > /output/x86__amx_64.rc
/bin/busybox timeout 40 /kst/x86__apx_64 > /output/x86__apx_64.out 2>&1; echo $? > /output/x86__apx_64.rc
/bin/busybox timeout 40 /kst/x86__avx_64 > /output/x86__avx_64.out 2>&1; echo $? > /output/x86__avx_64.rc
/bin/busybox timeout 40 /kst/x86__check_initial_reg_state_64 > /output/x86__check_initial_reg_state_64.out 2>&1; echo $? > /output/x86__check_initial_reg_state_64.rc
/bin/busybox timeout 40 /kst/x86__corrupt_xstate_header_64 > /output/x86__corrupt_xstate_header_64.out 2>&1; echo $? > /output/x86__corrupt_xstate_header_64.rc
/bin/busybox timeout 40 /kst/x86__fsgsbase_64 > /output/x86__fsgsbase_64.out 2>&1; echo $? > /output/x86__fsgsbase_64.rc
/bin/busybox timeout 40 /kst/x86__fsgsbase_restore_64 > /output/x86__fsgsbase_restore_64.out 2>&1; echo $? > /output/x86__fsgsbase_restore_64.rc
/bin/busybox timeout 40 /kst/x86__ioperm_64 > /output/x86__ioperm_64.out 2>&1; echo $? > /output/x86__ioperm_64.rc
/bin/busybox timeout 40 /kst/x86__iopl_64 > /output/x86__iopl_64.out 2>&1; echo $? > /output/x86__iopl_64.rc
/bin/busybox timeout 40 /kst/x86__lam_64 > /output/x86__lam_64.out 2>&1; echo $? > /output/x86__lam_64.rc
/bin/busybox timeout 40 /kst/x86__mov_ss_trap_64 > /output/x86__mov_ss_trap_64.out 2>&1; echo $? > /output/x86__mov_ss_trap_64.rc
/bin/busybox timeout 40 /kst/x86__nx_stack_64 > /output/x86__nx_stack_64.out 2>&1; echo $? > /output/x86__nx_stack_64.rc
/bin/busybox timeout 40 /kst/x86__sigaltstack_64 > /output/x86__sigaltstack_64.out 2>&1; echo $? > /output/x86__sigaltstack_64.rc
/bin/busybox timeout 40 /kst/x86__sigreturn_64 > /output/x86__sigreturn_64.out 2>&1; echo $? > /output/x86__sigreturn_64.rc
/bin/busybox timeout 40 /kst/x86__sigtrap_loop_64 > /output/x86__sigtrap_loop_64.out 2>&1; echo $? > /output/x86__sigtrap_loop_64.rc
/bin/busybox timeout 40 /kst/x86__single_step_syscall_64 > /output/x86__single_step_syscall_64.out 2>&1; echo $? > /output/x86__single_step_syscall_64.rc
/bin/busybox timeout 40 /kst/x86__syscall_arg_fault_64 > /output/x86__syscall_arg_fault_64.out 2>&1; echo $? > /output/x86__syscall_arg_fault_64.rc
/bin/busybox timeout 40 /kst/x86__syscall_nt_64 > /output/x86__syscall_nt_64.out 2>&1; echo $? > /output/x86__syscall_nt_64.rc
/bin/busybox timeout 40 /kst/x86__syscall_numbering_64 > /output/x86__syscall_numbering_64.out 2>&1; echo $? > /output/x86__syscall_numbering_64.rc
/bin/busybox timeout 40 /kst/x86__sysret_rip_64 > /output/x86__sysret_rip_64.out 2>&1; echo $? > /output/x86__sysret_rip_64.rc
/bin/busybox timeout 40 /kst/x86__sysret_ss_attrs_64 > /output/x86__sysret_ss_attrs_64.out 2>&1; echo $? > /output/x86__sysret_ss_attrs_64.rc
/bin/busybox timeout 40 /kst/x86__test_mremap_vdso_64 > /output/x86__test_mremap_vdso_64.out 2>&1; echo $? > /output/x86__test_mremap_vdso_64.rc
/bin/busybox timeout 40 /kst/x86__test_shadow_stack_64 > /output/x86__test_shadow_stack_64.out 2>&1; echo $? > /output/x86__test_shadow_stack_64.rc
/bin/busybox timeout 40 /kst/x86__test_vsyscall_64 > /output/x86__test_vsyscall_64.out 2>&1; echo $? > /output/x86__test_vsyscall_64.rc
echo CASE_CORRECTNESS_END > /dev/console
/bin/busybox dmesg > /output/dmesg

set +e
/bin/busybox touch /output/program-counts-stop
wait "$stats_pid"
echo $? > /output/program-counts.rc
/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_APPLICATIONS_END > /dev/console
