# Real tmpfs Slice Feasibility Audit

Date: 2026-08-15

Verdict: feasible under the experiment's explicit no-existing/no-concurrent-
mmap premise. A route only in `vfs_read()`/`vfs_write()` is not sufficient.

## Complete boundary for the declared inode

Split the existing tmpfs entries in `mm/shmem.c` into routed wrappers and
native bodies:

```c
static ssize_t __shmem_file_read_iter(struct kiocb *, struct iov_iter *);
static ssize_t __shmem_file_write_iter(struct kiocb *, struct iov_iter *);

static ssize_t shmem_file_read_iter(struct kiocb *iocb, struct iov_iter *to)
{
	return ebpfos_shmem_read_iter(iocb, to, __shmem_file_read_iter);
}
```

The same pattern applies to writes. The native provider calls the split body
directly, so it cannot recurse through `file->f_op`. This boundary also catches
direct `->read_iter`/`->write_iter` callers in AIO and io_uring.

Managed-inode gates must reject splice/sendfile, mmap, truncate/setattr,
fallocate, copy-file-range, and seek-data/seek-hole. The syscall/route audit
must reject readv/writev, AIO, io_uring, and kernel-I/O activity in a main run.
Attach rejects an existing VMA. That check alone does not close an attach/mmap
TOCTOU, so the first experiment assumes no concurrent mmap; a general P0 proof
requires a mapping transaction gate.

## Route lifetime and attach frontier

`struct inode` receives an optional `struct ebpfos_inode_route __rcu *` that is
initialized in `inode_init_always_gfp()`. A dedicated SRCU domain is required
because the null-route path sleeps in the native tmpfs body.

- A null-route call keeps its SRCU read lock across the native body.
- Enrollment publishes an ACTIVATING route, calls `synchronize_srcu()`, then
  snapshots native state and changes the route to ACTIVE. New routed calls hold
  a kref and wait at the per-inode operation lock.
- Inode destruction replaces the route pointer with NULL, waits for SRCU, and
  drops the inode-owned kref. Live detach is excluded.
- Lock order is route operation lock before `inode->i_rwsem`. Paths such as
  `shmem_setattr()` that already hold the inode lock perform only a lockless
  managed check and reject; they must not acquire the route lock.

The route operation lock serializes bounded transitions and commit/delta
records. Bulk copy/import runs outside it; commit holds it only to close the
frontier and publish. Separate application OFDs remove accidental
`file->f_pos_lock` serialization before route admission.

## Provider verifier mode and references

Plain `BPF_PROG_TYPE_SYSCALL` is unsafe for a provider: it exposes `sys_bpf`,
kallsyms, tracing helpers, and kfuncs. Add an eBPFOS-provider `BPF_PROG_LOAD`
flag and record it in `prog->aux`. In this mode:

- require SYSCALL plus SLEEPABLE;
- expose only the provider context and `map_lookup_elem`;
- reject every kfunc;
- require exactly one used ordinary ARRAY map with the schema's fixed key,
  value, and entry count and no BTF record, spinlock, timer, kptr, map-in-map,
  percpu state, or mmapable state;
- recheck the aux bit and exact `used_maps[0]` identity at attach.

The provider owns independent references from `bpf_prog_get_type_dev()` and
`bpf_map_get()` and releases them through `bpf_prog_put()`/`bpf_map_put()`.
Invocation must mirror syscall test-run's sleepable recursion wrapper around
`bpf_prog_run()`; the KVM configuration already enables the required JIT.

## UAPI projections and copies

The route owns the visible logical size. Provider output supplies new size and
position; the nucleus validates bounds but does not compute append semantics.
Only `kiocb->ki_pos` changes in a routed call. `shmem_getattr()` and managed
`llseek(SEEK_END)` project visible size. Native `inode->i_size` and page-cache
state remain a stale recovery representation after cutover.

Use full `iov_iter` copies. A write copies all input before provider mutation;
a read copies provider output before exposing success. A partial copy is not a
provider commit. The experiment allows a per-inode operation mutex to serialize
transitions; it does not claim lock-free append.

## Hard boundary

The first slice can establish mediation for the frozen syscall/workload
closure. It cannot establish complete P0 while attach can race an uninstrumented
mmap transaction, and it cannot claim that BPF-map allocation, VFS, the
verifier, or the nucleus have left Linux.
