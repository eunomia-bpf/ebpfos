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
exported global functions. Native, verified and privileged trusted programs
can share one link; trusted versions retain their unverified tier.

Creation checks every member before publishing the link. The global backend
supports compiler-reserved and inactive ftrace entry NOPs in one journal
transaction, as well as supported direct callers of module `noinstr` entries.
Conflicting tracing or probe owners refuse before publication; no tracing
handler is installed on the linked call path. Cgroup links select a complete syscall table and require no entry NOPs. Update arrays have the same complete, ordered targets as creation;
expected fds compare actual program objects, rather than caller-chosen revision
numbers. Failed preparation or comparison leaves the active entries unchanged.
An active owner refuses a competing link. Detach restores the original entry or caller instructions;
inactive versions retain their program and module references until the reliable
stack scan permits retirement. No invocation wrapper or counter is installed.

For a module `noinstr` entry, cold preparation decodes the resident module's
sized function bodies with Linux's x86 instruction decoder. It binds every
five-byte direct call and tail jump to that entry, preserving CALL versus JMP
and the original destination for restoration. It adds no entry NOP. Exported
targets refuse because other modules can acquire callers later; short,
prefixed and conditional branches to the target, unsized bodies and decode
failures also refuse. Each native replacement must itself reside in module
`noinstr` text. Update reuses the original immutable caller inventory. A
stopped-CPU transaction first checks all displaced task/idle stacks against
the source module and retained versions, then publishes caller instructions
and any reserved entries or table default together. A held frame leaves the
old publication intact; final close retains code and retries. The source
contract must exclude indirect callers, outside-module callers, mutable call
bindings, NMI/MCE and the transaction's own users. These obligations are not inferred by the
instruction decoder. Core-kernel caller discovery and automatic component
entry completeness remain pending; this module-local backend is not general
`noinstr` admission.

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
cgroup attachment does not rewrite shared direct calls. The first owned-layout migration form is described below. The source differential contract, complete source-unit and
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
Global table-only links publish one immutable selection; cgroup links may
include both syscall roots and operations tables in their task table. A global
link can also combine reserved direct entries and operations maps. Its cold
update publishes the table default and all entry instructions in one stopped-CPU
transaction. Every instruction and both complete arrays are checked before
publication. Old same-layout calls and objects retain their code and creation
selection. The source contract must exclude NMI and transaction users, as for
the owned-state backend; this is not admission of NMI entry points. Each scope
currently has one complete operations selection, rather than independent
composition of disjoint table links. No method selector or invocation counter
is installed.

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

A staged owned-layout transaction uses `rt_entry_epoch_link`, which sets
`BPF_F_ENTRY_EPOCH` on a global entry link. This first form requires module
BTF, reserved entries or the supported module-local `noinstr` callers, and no
operations maps or cgroup attachment. The link
excludes other entry links over that source module while active. Its stopped
stack scan includes the whole resident module and every retained replacement
graph, so internal helpers and sleeping old calls also prevent migration.
These checks run only at update or detach.

`rt_entry_epoch_update` supplies complete program arrays plus
`migration_prog_fd` and `reverse_prog_fd`. Both callbacks are separate staged
native program objects from the source module with `int(unsigned int)` ABI.
`BPF_ENTRY_EPOCH_APPLY` saves current state and performs the generated
conversion; `BPF_ENTRY_EPOCH_UNDO` restores its complete snapshot after any
failure. The callback must use preallocated stable storage and must not sleep,
allocate or depend on NMI users while CPUs are stopped. The existing text
transaction checks every old instruction before the callback and publishes
all data and entries before CPUs resume. A failed callback invokes UNDO with
text unchanged. An unsuccessful undo poisons and retains the journal rather
than freeing possibly reachable code.

The retained inverse converts current values, rather than replaying the
snapshot from an earlier successful update. Detach runs that inverse before
restoring original entries; a refusal leaves the active link intact. Final
close retains its code and retries restoration if old frames still exist.
An explicit reverse update uses the same retained callback objects in the
opposite order and clears the outstanding layout epoch. Separate program
objects distinguish the two directions, even if an involutive conversion
uses the same native function for both. This first form
supports one outstanding layout epoch per link; another unrelated conversion
is refused until reversal. Ordinary same-layout updates retain the inverse.
Link info, fdinfo and bpftool expose the mode and both callback program IDs.

These callbacks are source-built native exceptions, not verified migration
programs. BTF supplies field layouts and the existing migration compiler
supplies the conversion; neither supplies ownership, population completeness,
source equivalence or object lifetime. Those remain source-contract
obligations. Dynamic populations, pointer/reference migration, shared owned
types across modules, operations-object migration and first-access migration
are outside this first form. Offset-only changes still use CO-RE/current
headers, and additions use side tables before an epoch is considered.
