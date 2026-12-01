# io_end deferred-conversion context (RQ2, RQ4)

Producer2548 completed the stored-decision and type-layout stage. This next
component version adds a held view reference to each request's side payload
(expected size 24 bytes), then uses it in ext4's existing deferred completion
loop. It keeps the original allocation, refcount and completed-I/O list.

Capture takes a reference to the current mm binding's view under that mm's
read lock, independently of the task decision reference. Later rebinding of
that user mm cannot replace this held view object. A request created without
an mm/view or task decision records those explicit NULLs. This is the actual
io_end creation context: background writeback is not automatically attributed
to the earlier application writer. The frozen view API also propagates
unrelated global text changes; retaining a view does not snapshot every
global entry-link update.

For each request spliced into ext4's worker-local completion list, enter takes
independent references to its decision and view under RCU. After leaving RCU
and the inode's list lock, it allocates a fresh mm and full task binding, uses
the existing kthread_use_mm, and binds the held view exactly once. Allocation
and binding use a filesystem-reclaim exclusion scope. The temporary task
binding supplies the held decision and its selected syscall table, allowing
nested object resolution to see the same enclosing decision. The conversion
then runs through the original ext4_end_io_end call, including its final free.

Leave restores the worker's previous binding and syscall pointer, calls the
existing kthread_unuse_mm, releases the temporary mm, and drops its independent
references. The frozen private-mm unuse path switches to init_mm before the
mm can be destroyed. Thus the worker's context references survive the original
io_end's final free inside the conversion call. The sleepable conversion does
not use the non-scheduling temporary-mm API.

If allocation or binding fails, enter unwinds its temporary resources. The
request and remaining local batch are prepended back to the original inode
completion list under its lock, and the existing work is queued again. No bio,
request or captured origin is freed on that path, and conversion is not run
under a substituted default context. Requests predating installation, which
have no side entry, retain their original completion path. These paths are
source implementation, not observed fault-injection outcomes.

The two private record declarations used by this adapter (ptview_mm and the
non-PLT ebpfos_task_rule) are copied as declarations directly from the frozen
source into the single candidate translation unit by the producer. No kernel
file or public ABI is edited. The producer plan retains the exact declarations
and source hashes; resulting BTF will be compared with the already-retained
image type records. The original two constructor call sites use GFP_KERNEL.
The completion hook has only the existing workqueue callback as its caller.
No new kernel-thread scheduling or publication checks are introduced.

This version has not been loaded or executed. Actual map sharing, consumer
coverage across private copies, callbacks created before installation,
rollback covering every final free, legacy-global code ownership and physical
retirement remain open. It does not migrate a live 16-byte map: the previous
16-byte component versions were never loaded. Prepared source and emitted
objects cannot establish the four guarantees under application load. The next
job only prepares this new component version with the existing producer; no
image, Native, tool or application build is requested.
