# Process death does not release a file retained by another process

The [blocked-reader exit prototype](../../experiments/proto/pipe-reader-exit/README.md)
ran 24 native KVM cases with ring and linear objects: a sibling's `exit_group`
or parent `SIGKILL`, with and without a parent reader alias. All waits unwound
with internal `-ERESTARTSYS`, leaving zero read bodies, waiters and registered
wait entries at reap. No read result reached user space. Reader-file release
had occurred in the twelve cases without an alias; in the other twelve it
waited for parent close. Every reader release observed clean wait state.

The trap is treating process death as object or component retirement. An
inherited descriptor in another process still owns the same open file
description. Cleanup of the dying task's wait does not remove that reference.
This prototype also retained a writer endpoint for inspection; object
allocation survived reader release until the writer was closed. All 24
allocations were eventually freed.

The native source explains the separate steps:
[prepare_to_wait_event](../../kernel/kernel/sched/wait.c) detaches the wait
entry when a signal is pending and returns `-ERESTARTSYS`;
[ksys_read](../../kernel/fs/read_write.c) retains the selected file around
`vfs_read`; [do_group_exit and do_exit](../../kernel/kernel/exit.c) kill sibling
threads and perform file/task-work cleanup; and
[__fput](../../kernel/fs/file_table.c) calls the file's release method on its
last reference, then drops its operations reference. An active-body counter
set just before return is only a diagnostic, not a stack-quiescence proof.

For switching, retain the code needed by entered calls, surviving files and
their release callbacks until those owners have finished. Exit cannot serve
as a universal substitute for those lifetimes. The bounded run studies
interruptible native waits and native module ownership; it executes no eBPF
and does not establish global compiled-code retirement. See the
[analysis and CSV](../../experiments/proto/pipe-reader-exit/analysis.md) for
raw evidence, timings, the clock diagnostic and limitations.
