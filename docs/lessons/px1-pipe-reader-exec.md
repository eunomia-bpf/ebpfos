# Exec ends a sibling call without replacing a surviving file's operations

The [sibling-exec prototype](../../experiments/proto/pipe-reader-exec/README.md)
ran 24 native KVM cases with ring/linear objects and the reader descriptor's
close-on-exec flag set or cleared. Every original interruptible read unwound
with internal `-ERESTARTSYS`; its thread disappeared and no completion was
reported. All twelve surviving descriptors retained their original object
layout and read method, and the new program image read 32 checked bytes through
each. The twelve flagged descriptors were closed and returned `EBADF`.

The trap is treating replacement of a user program image as replacement or
retirement of its kernel objects. Exec can remove an in-flight sibling while
leaving the same open file description available to new calls. Choosing a new
kernel implementation for a process at exec must still respect the layouts,
methods and release callbacks owned by those surviving files. In this native
diagnostic, the opposite task selector changed creation policy only; it did
not redirect an installed file's operations.

The source separates the steps. In
[begin_new_exec and de_thread](../../kernel/fs/exec.c), exec kills other threads
and waits for their exit before unsharing the file table and applying
close-on-exec. [zap_other_threads](../../kernel/kernel/signal.c) sends `SIGKILL`
to the siblings; [prepare_to_wait_event](../../kernel/kernel/sched/wait.c)
removes this interruptible wait's entry on a pending signal. Then
[do_close_on_exec](../../kernel/fs/file.c) closes only the flagged descriptors.
A surviving file keeps its installed operations until
[final file release](../../kernel/fs/file_table.c).

Parent dropped every reader alias before exec, held a writer for inspection,
and observed clean wait state at each final reader release. All 24 allocations
were eventually freed and the native module unloaded. An active-body counter
set just before C return is a diagnostic, not a proof of stack quiescence.
The [analysis and CSV](../../experiments/proto/pipe-reader-exec/analysis.md)
record timings, retained raw, the tracing-clock diagnostic and limitations.
No eBPF or actual component replacement ran, and the bounded experiment does
not establish global compiled-code retirement or failed-exec behavior.
