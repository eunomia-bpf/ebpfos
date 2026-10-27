The kernel entry-link interface uses the normal BPF object namespace. The C
helpers in `entry_bpf.h` use these commands; pinning, reopening, inspection and
detachment use libbpf's existing functions.

| Operation | UAPI |
|---|---|
| Load a staged native function | `BPF_PROG_LOAD`, `BPF_PROG_TYPE_NATIVE`, `BPF_TRACE_ENTRY`, `attach_btf_obj_fd`, `attach_btf_id` |
| Create a global replacement | `BPF_LINK_CREATE`, `BPF_TRACE_ENTRY`, `target_fd` = source BTF fd, `entry.count`, `entry.target_btf_ids`, `entry.prog_fds` |
| Create a cgroup replacement | `BPF_LINK_CREATE`, `BPF_CGROUP_ENTRY`, `target_fd` = cgroup v2 fd, the same target and program arrays |
| Replace every member | `BPF_LINK_UPDATE`, `entry.count`, `entry.prog_fds`; optionally `BPF_F_REPLACE` and `entry.old_prog_fds` |
| Inspect members | `BPF_OBJ_GET_INFO_BY_FD`, `bpf_link_info.entry`: count, source BTF object ID, revision, target BTF IDs, program IDs, detached, cgroup ID |
| Restore original entries | `BPF_LINK_DETACH`, or close the final reference after removing any pin |

BTF fd zero selects vmlinux. A positive fd selects loaded module BTF. A native
program owns a reference to source-built, resident kernel/module text and its
BTF; loading arbitrary user text or an address is unsupported. Native programs
require `CAP_SYS_ADMIN`, are unverified, and appear as `native` and `staged` in
bpftool. Ordinary verified versions retain the existing tracing-program ABI:
`BPF_TRACE_REPLACE` with `BPF_F_EBPFOS_COMPONENT`, and independently checked
exported global functions. Native and verified programs can share one link.

Creation checks every member before publishing the link. The global backend
supports compiler-reserved entry NOPs and refuses batches containing ftrace
sites. Cgroup links select a complete syscall table and require no entry NOPs. Update arrays have the same complete, ordered targets as creation;
expected fds compare actual program objects, rather than caller-chosen revision
numbers. Failed preparation or comparison leaves the active entries unchanged.
An active owner refuses a competing link. Detach restores the original NOPs;
inactive versions retain their program and module references until the reliable
stack scan permits retirement. No invocation wrapper or counter is installed.

Cgroup attachment uses the nearest attached ancestor in cgroup v2. An update,
move, fork or exec queues a complete immutable table; each task publishes it
at return to user mode after its old syscall graph finishes. A child cgroup
may override its parent. Detach, final close or cgroup removal restores the
nearest ancestor's selection or the global table. Interrupts and kernel
threads keep the global binding. Selection does not add a test to an ordinary
call. The link owns its table; tasks independently retain the table and code
through old calls. The former public per-task kfunc interface is removed.

This step supports syscall roots and code leases for private members. A
component's source-built caller chain must already call its private members;
cgroup attachment does not rewrite shared direct calls. Per-object selection,
BTF-generated operations-table objects and owned-layout migration through
`BPF_LINK_UPDATE` remain pending. The source differential contract, complete source-unit and
shared-type checks still need integration with the component linker; native
programs are trusted source-built exceptions, not verifier admissions. The old
entry-journal ioctl, entry-journal kfuncs and exported fd-based epoch interface
are removed from this kernel. Historical frozen-image replay sources target
their recorded older kernels and do not provide an alternate interface here.
