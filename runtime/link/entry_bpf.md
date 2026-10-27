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
cgroup attachment does not rewrite shared direct calls. Owned-layout migration through
`BPF_LINK_UPDATE` remains pending. The source differential contract, complete source-unit and
shared-type checks still need integration with the component linker; native
programs are trusted source-built exceptions, not verifier admissions. The old
entry-journal ioctl, entry-journal kfuncs and exported fd-based epoch interface
are removed from this kernel. Historical frozen-image replay sources target
their recorded older kernels and do not provide an alternate interface here.

Generated operations tables use `BPF_MAP_TYPE_OPERATIONS`. Creation takes the
Linux structure ID in `btf_vmlinux_value_type_id`, its actual native table VAR
ID in `map_extra`, key size 4, value size equal to the structure's BTF size,
and one entry. BTF fd zero means vmlinux; module tables use
`BPF_F_VTYPE_BTF_OBJ_FD` and `value_type_btf_obj_fd`. The kernel resolves the
VAR's persistent storage and derives every direct method slot from BTF.
No per-structure kernel interface or hand-written member list is registered.

Populate key zero with one structure-sized zeroed value. Each selected method
slot contains its program fd as a 64-bit integer; zero keeps the native method.
All other bytes must be zero: owner pointers, flags, locks and other data stay
native. Every selected member passes the same cold ABI and execution-context
checks as an entry replacement. A failed population leaves the object empty.
A populated map is immutable; a new version uses new maps. Lookup returns
program IDs in those slots, and never exposes kernel code addresses. BPF
program helpers cannot read the private table or populate it. The C helper
`rt_operations_map_create` creates this ordinary map object; libbpf handles
update, lookup, pin and reopen.

`rt_entry_objects_link` and `rt_entry_objects_update` carry complete ordered
program and operations arrays through the existing BPF link commands. The
kernel checks expected map identities and preserves the original ordered
VAR/type targets during update. `bpf_link_info.entry.operations_ids` and
bpftool list the selected map IDs; bpftool map listing and dump expose the
native structure, BTF object and VAR IDs and each selected program ID.
Global table-only links and cgroup links publish their table arrays together.
A cgroup link may include both syscall roots and operations tables. Global
links containing both patched text and table objects are currently refused:
the two backends do not yet have a common publication point. Each scope
currently has one complete operations selection, rather than independent
composition of disjoint table links.

The existing inode and socket creation consumers resolve the generated map
once and keep their ordinary object references. File creation now resolves
all BTF-described methods after its final native open, including pseudo-file
creation, and releases its map reference after the final native release.
Cloning a bound file retains that same map. No release wrapper or per-method
selector is installed. New objects use the creator's published cgroup
selection, falling back to the global selection. Existing objects retain
their creation version across moves, updates and detach; detach restores
native selection for future objects. Code and original table modules remain
held through the existing reliable stack scan. The old private function-view
and object-view constructors and their kfunc interface are removed.

The image encoder must retain ordinary native VARs (`global_var` with pahole
1.31). Before publishing BTF, resolve_btfids matches each DATASEC cell to its
actual ELF allocation and removes stale or overlapping declarations. Module
creation consumers resolve compiler-generated `.BTF_ids` once with
`btf_module_type_id` after module BTF relocation; an original distilled ID is
not a live module type number. These are build/load operations.
