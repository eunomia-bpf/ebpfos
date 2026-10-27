The anonymous-inode diagnostic uses Linux's own anonymous-file constructors
and calls its captured method from a kernel worker, including the held RCU
reader control. `runtime.process.inode_check` runs that fixture through
`runtime.link.api.Session` and the saved plan runs through `tools/rt.py session`.

The regular-file observation calls `setattr` and `getattr` through the actual
inode's captured table fields, 64 times each, from a kernel worker. A file
reference keeps the inode/path live. The worker owns a mount write reference
and the inode lock, sets the existing mode and checks the returned attributes.
The version bodies have no added instrumentation. These are explicit test
calls, not counts of all VFS traffic or a concurrency proof.

`runtime.process.ramfs_check` builds two pairs of unmodified Linux
`simple_setattr`/`simple_getattr` bodies from full `fs/libfs.c`. `ramfs.c` checks
mode changes, shrink/regrow data, holes, descriptor duplication, fork, hard
links, symbolic links and rename. Reopening under another view must preserve
the cached inode's original binding. An isolated cached-inode phase checks
module retention after all creating processes and file descriptors exit;
removing its final names releases code. A second phase checks coexisting
views, revocation and unmount cleanup.

The native oracle uses its own configured observer. The ORC and frame-pointer
images have different `struct module` layouts, so rebuild external modules
with each image's actual configuration. The native observer needs no module
BTF registration; replacement modules keep BTF and use the ordinary binding
checks. [Ramfs analysis and CSVs](../../experiments/rt-linking/ramfs-20261026/analysis.md)
record both the initial mismatch and successful runs.

`runtime.process.tmpfile_check` uses `tmpfile.c` with the existing regular-file
observer and two previously built native source versions. Separate creators
transfer nine `O_TMPFILE` descriptors to a global receiver with `SCM_RIGHTS`.
After view unlink/revocation, `linkat(AT_EMPTY_PATH)` publishes three names,
three `O_EXCL` link attempts retain `ENOENT`, and three spare objects close
without names. Reopen, dup and fork preserve identity and method selection.
The final retained name pins code with all file descriptors closed; removing
it releases code while the receiver and mount remain alive. Both the library
and command are compared with separate native boots. [Steps and CSVs](../../experiments/rt-linking/inode-tmpfile-20261026/analysis.md).

`runtime.process.tracefs_check` uses `tracefs-client.c`, `tracefs-device.c`
and `tracefs-control.h` to create real tracing instances under object views.
The observer captures each directory's operations and setattr addresses,
enters setattr and getattr 64 times from a kernel worker, and compares mode,
size and block count with the actual inode. The client checks ordinary chmod,
stat and negative lookup, existing global objects, cross-view access and code
ownership after unlink/revocation. Removing the final retained instance must
permit stock module removal. The boot-created instances parent stays global;
this does not execute a new private instance-parent table. Separate native
boots use the same image and observer. [Steps and CSVs](../../experiments/rt-linking/table-calls-20261027/analysis.md).

`runtime.process.proc_check` uses `proc-client.c`, `proc-device.c` and
`proc-control.h` for the fd, fdinfo, map_files, net, namespace, process-link,
task and thread-comm inode tables. Clients hold O_PATH descriptors (including
the symlink inode itself), clear selection and call the inode's captured
setattr from a worker: 64 denied mode changes and 64 empty-attribute calls per
observation. Ordinary fchmodat2 refusals and stat results match separate
native boots. Each native background client has the same temporary readiness
descriptor count as the bound client, so the fd-directory size is comparable.
The boot task's pre-existing namespace directory stays global under selected
clients. Both clients remain alive after closing their descriptors to test
cached inode ownership; exit flushes their procfs inodes and permits stock
module removal. [Steps and CSVs](../../experiments/rt-linking/table-records-20261027/analysis.md).

`runtime.process.shared_inode_check` tests a shared immutable inode table
through the same library and command. `shared-client.c` uses normal tmpfs
unlink and overwrite-rename syscalls while keeping the replaced target open.
`shared-device.c` compares the retained directory inode, full operations table
and original method address before and after each window. Its entry observer
uses the reserved offset zero confirmed for this actual ELF. The existing
PID-scoped scheduler tracer counts calls to both unchanged-source native
shmem_unlink versions and to the original shmem_rename2 parent; it adds no
instrumentation to those bodies. Two selections, restoration, wrong-owner
refusal, module removal and separate native boots are recorded in the
[steps and CSVs](../../experiments/rt-linking/owned-callers-20261027/analysis.md).
The shared method switch applies to all users of that original table; it does
not create another inode table or a private scheduler class.

`runtime.process.pidfs_check` uses `pidfs-client.c`, `pidfs-device.c` and
`pidfs-control.h` through the same Session library and session command. Each
creator opens a pidfd for its child, duplicates it, clears selection and opens
the same PID again; all descriptors retain one inode binding. The kernel worker
calls that inode's getattr field 64 times per observation, then checks both
original mapping sentinel objects through the selected native mnt_idmap_get.
Its diagnostic bootstrap is linked with six unchanged Linux version objects;
no version body gains observation code. Unlink retention, revocation and stock
module removal after descriptor close happen before creator and child exit.
Separate native boots load the same observer with the replacements unbound.
[Steps and CSVs](../../experiments/rt-linking/pidfs-data-20261027/analysis.md)
retain explicit call counts, sentinel-only branch coverage and both public
interfaces.

`runtime.process.proc_root_check` uses `proc-root-client.c`,
`proc-root-device.c` and `proc-root-control.h` through Session and the session
command. The observer includes the actual configured private proc header,
reads the original exported proc_root object and creates/removes three proc
directories. Each window makes 192 ordinary stat and 192 worker getattr
calls over the same inode and immutable table. The existing all_tasks tracer
observes both native version entries without modifying their Linux bodies.
The original/restored windows have zero replacement hits. Native comparison
keeps absolute process/link counts and checks their source-defined relation;
separate boots need not have equal process totals. This is shared method
binding; proc root private copying still refuses. [Steps and CSVs](../../experiments/rt-linking/proc-root-data-20261027/analysis.md).

The [record-padding execution/CSVs](../../experiments/rt-linking/record-padding-20261027/analysis.md) add symlink.c: a normal bpffs mount exercises creation, readlink, attributes and removal on four CPUs, with existing generation probes used only for diagnostics. The two native source generations import the original public symlink operations object after its complete initializer and padding comparison. Both Session and rt session match separate native boots and retire. The first missing RAM archive and successful serial control stay separate; no performance or general interleaving proof is claimed.

The [namespace inode execution and CSVs](../../experiments/rt-linking/namespace-bindings-20261027/analysis.md) use namespace.c, namespace-device.c and namespace-control.h to hold a target PID namespace-directory inode and its symlink, then call the captured lookup from workqueues on four CPUs. The client clears task selection, checks both original data addresses, closes probe descriptors before probe removal and creates its own reference namespace inode only after clearing selection. Both interfaces retain/revoke two source versions and remove their module before releasing the creators. These are native diagnostic versions, not eBPF admissions or performance measurements.
