# Linking: dyn link in eBPF's own form

Operator, 2026-10-27: "这个必须变成同一个形态, 确保同一个形态". Linking, selection and versions use eBPF's existing objects and tools. A verified eBPF version and a staged native version have the same form; nothing runs beside them as a separate system. The journal mechanism described in [staged-plan.md](staged-plan.md) (entry NOP, batched text update, retained code, stack-checked retirement) becomes the implementation behind these objects. Its ioctl interface is replaced, not kept in parallel.

## Objects

| Concept | eBPF object | Notes |
|---|---|---|
| A version of one function | a program fd from `BPF_PROG_LOAD` | Verified eBPF versions are ordinary programs: verifier, JIT, BTF. A staged native version is loaded through the same call as a privileged program type whose body is native code built from source, together with its BTF. It is not verified, it is counted, and it disappears in the end state. |
| A component version | one BPF object (libbpf skeleton) | It holds one program per member function and one operations-table object per implemented table. |
| Replacing functions in place | a new bpf_link type, entry replacement | `BPF_LINK_CREATE` takes the targets' BTF IDs (the native functions) and the program fds. One link may cover many targets, as `kprobe_multi` does; that is one transaction. |
| Switching versions | `BPF_LINK_UPDATE` | It swaps every target of the link atomically, which is the journal's generation switch. A layout change in an owned type runs the migration epoch inside the update ([shared-data.md](shared-data.md)). |
| Rolling back | detach (closing the last reference) | Every target returns to the original native code. Old code is retired only after the stack check. |
| Keeping a link without a process | pin in bpffs | |
| Per-process selection | a cgroup attachment of the link | Tasks in the cgroup use the selected versions at their syscall boundary and for objects they create. This replaces the separate per-task table. Interrupts and kernel threads use the global binding. |
| Per-object selection | an operations-table object in the style of struct_ops | Its type is generated automatically from the Linux structure's BTF (`file_operations`, `inode_operations`, `sched_class`, `proto`, …), so no interface is written by hand. An object resolves its table once at creation, from its creator's cgroup selection or the global one. |
| Inspection | bpftool | `bpftool prog`, `link` and `map` show every version, binding and table. Native versions are marked as staged. |

## Checks

All checks happen at link creation or update, and nothing is added on the call path. The checks are:
- BTF prototype and ABI of every target;
- execution context;
- the verifier, for eBPF programs;
- the differential contract, for changed versions;
- co-running compatibility on shared types;
- link-unit completeness;
- the owned-type layout version.

A failed check refuses the link or the update. The previous state is untouched.

## Cost

A call to a linked function is a direct jump at its entry, the same as before. Selection per cgroup and per object costs nothing per call: syscall dispatch and operations-table dispatch are already indirect in Linux, and the selected table is resolved at the task's syscall boundary or at object creation.

## Upstream shape

The entry-replacement link type, the cgroup attachment and the generated operations-table objects are generic and privileged. The native program type is a staged exception and is removed once every function has a verified version.
