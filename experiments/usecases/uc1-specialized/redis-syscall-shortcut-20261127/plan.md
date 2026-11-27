# Redis per-process read/write syscall shortcut

Coordinator selection19:24UTC,2026-11-27:implement candidate3 in the existing
single-component producer,publish trusted only to the Redis task/cgroup,
compare one five-pair cohort of unchanged Redis GET/SET throughput and p99,
record an unchanged peer service. SMC1/4 are excluded by frozen configuration.
No verifier/site outcome gates publication;all verdicts remain alongside data.

Decision written before production/measurement:for each GET and SET workload,
compute the five candidate-minus-stock throughput differences and their
median;positive means a kept gain for that workload,nonpositive means no
kept gain. Keep p99 deltas,each pair,integrity and publication/restoration
beside it. Integrity/publication/restoration must pass for a valid kept gain.
Do not add all-five,percentage,zero-noise,quiet-host or a both-workloads-must-win
gate. If the two directions differ,report mixed and hand the component-level
retention choice to the coordinator rather than invent a conjunction.
Exactly five pairs,alternating order,ten arms once. No repeat without a named
execution bug or operator authorization. Existing GET-cache cohort2097 is a
different completed-or-running component;do not repeat or combine its cache.

The frozen x86 entry uses current->ebpfos_syscalls[nr]. Publish actual
__x64_sys_read and __x64_sys_write entries,not merely ksys_* callees which the
Native wrappers could bypass. Existing prepare.py gains entry-function to
select macro-generated publication entries while replacing ordinary ksys_*
definitions;the producer/binder/package are unchanged. Always-inline the
specialized ksys definitions so actual syscall entry bodies contain the path,
without a call back into the unchanged Native ksys definitions.

Retain the original fd_pos acquisition/reference cleanup and file position
path. It is not sound to cache an arbitrary fd->file pointer across reuse.
For a stream socket whose installed ops and protocol callbacks are the stock
IPv4 inet/TCP methods,construct the same sync kiocb/msghdr/UBUF iterator and
call tcp_recvmsg/tcp_sendmsg directly. All other descriptors and substituted
protocols/ULPs use the byte-preserved original vfs_read/vfs_write fallback.
This bypasses VFS read_iter/write_iter plus socket and protocol indirect
dispatch,while keeping the reference acquisition that fd lifetime requires.

Preserve VFS f_mode/access_ok/rw_verify_area/MAX_RW_COUNT/security hooks,
zero-length read behavior,nonblocking/NOWAIT/NOSIGNAL flags,inet_send_prepare,
RPS and socket-length trace semantics,fsnotify/taskIO accounting,file write
freeze hooks and cleanup/position semantics. These are original behaviors,
not new safety guards. The socket/method predicate selects the specialization;
it does not authorize bypassing any original security call. No new global
state,maps,contracts,checks,helpers,compiler/verifier/JIT changes or image build.
The source trace thunks already exist in frozen Native ELF.

Use a dedicated new source/output directory;never rewrite guest-get.py or
run.py used by running2097. Run the existing ordinary and item19 reporting
path for the two entries,but trusted publication does not wait for approval
from these tools. Actual runtime tier and the per-task syscall binding are
recorded. Before measurement retain actual emitted entry/provider information.

Guest remains2GiB4vCPU/host0-3;retained Redis7.2.5 daemon io-threads4/readsyes,
benchmark threads4/seed42/SET+GET/n1000000/c32/r100000/d256/csv,existingwarmup.
No snapshot cache or extra prefill is needed for this component. Identical
workload in both arms. An unchanged peer HTTP service runs outside Redis's
cgroup through publication/live/restoration;record its PID/cgroup,known
response bytes/errors and existing scope/publication metadata. Non-socket
Redis fd activity and bad-fd/zero-length/socket semantics are observed in the
same real guest,not used to add a verifier gate. Keep Redis alive through withdrawal and compare the exact 100000-key snapshot
and binary sentinel again through the restored stock path before shutdown.
No other disk or kernel is prepared. Paper/story/design/settings unchanged.

Producer2102 lacked net/rps.h declaration;2103 compiles but send trace thunk
is not Native-callable and its image provider0_25100/lowered.bc is absent.
Compile the byte-preserved net/socket.c send trace thunk in this component
through existing support-function;receive remains an actual Native export.
No compiler/provider-map/export/Native changes. All failed raw is retained.

Runtime preparation uses the existing realtime.execute guest,pinning,host
contention and export paths. No preflight timing:the next measurement is the
single ten-arm cohort. Read/write fd observations are finite pre-window client
operations in the selected cgroup;the benchmark client remains outside it.
All socket selection predicates preserve stock protocol/ops;callback changes
are outside this Redis workload,which does not install a ULP. Scope records
and the outside peer are observed,not claimed as universal isolation proof.
