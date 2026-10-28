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

## Coverage limits and the plan for each (supplement, 2026-10-27)

- **Functions without an entry NOP (`notrace`).** These functions were built without a patchable entry, so there is nothing to patch. Most are `notrace` only to stop ftrace from recursing through its handler, and a link has no handler. Plan: build every function with an entry NOP in the link's own section, separate from ftrace's.
- **`noinstr` functions.** These run where instrumentation and breakpoint-based patching are unsafe: entry code, and code that runs before RCU is watching. Plan: switch them at their call sites rather than at their entry. The callers are few and known from the image. The switch happens under stop_machine, when no CPU is inside the region. Alternatively, they switch as part of their caller's link unit.
- **Init code (`__init`).** It runs once at boot and its memory is then freed, so it cannot be relinked at run time and does not need to be. Plan: count it separately as "boot only". Replacing it needs a boot-time link set applied before the init calls run, which is part of bootstrap (P8).
- **Incomplete inline copies.** A function inlined into callers switches only when every caller that holds a copy switches with it. Plan: complete each unit by including those callers, transitively, and report the units that stay incomplete because a holder is itself `noinstr` or init code.
- **Per-process selection for internal direct calls.** A direct call has one target in shared kernel text. Selecting per process at the call would need either a check on every call or per-process text, and both are excluded. Plan, following "Per-process kernels" in design.md (views publish their own bound direct calls): a per-process version of an internal function `g` also includes private copies of its callers up the call chain to the nearest binding point, which is a syscall entry or an operations-table method. The process enters its own chain at that point, and every call inside the chain is direct, so the per-call cost is zero; the cost is the code size of the chain. Chains reached only from interrupts, softirqs or shared workers have no owning process and use the global binding. Work done for an object follows the object's binding.

**Cost of the extra entry NOPs (supplement, 2026-10-27).**
- **What is added.** Functions that ftrace can trace already carry the five-byte entry NOP in this build, as in distribution kernels, so only the `notrace` functions gain one.
- **Run-time cost.** A five-byte NOP uses no execution unit. Its cost is decode bandwidth and five bytes of instruction cache.
- **Why measure anyway.** Some `notrace` functions are tiny and hot, such as clock reads and low-level helpers.
- **How it is measured.** The build with NOPs everywhere is compared with the current build on syscall microbenchmarks, a kernel compile and the evaluation workloads.
- **If the cost is measurable,** the hottest `notrace` functions get no NOP and switch at their call sites instead, as `noinstr` functions do, at zero cost for unchanged code.

**Scope of the coverage-limit plan (supplement, 2026-10-27).** Switch points are component entry points ([components.md](components.md)). The plan above is narrowed to entry points that lack an entry NOP or are `noinstr`. Functions inside a component, and per-process caller chains, need no mechanism of their own.

**Programs per component (correction, 2026-10-28).** This follows the original design ("Loading and linking"): one BPF object per component version, and one BPF program per entry point.
- **Members** that are not entry points are subprograms inside those programs, reached by direct BPF-to-BPF calls rather than through a link.
- **Global subprograms** are verified once on their own and shared by every program in the object.
- **Static subprograms** are verified in their caller's context.
- **The link** targets entry points only.

The earlier row in Objects saying "one program per member function" is superseded.

**The verification unit stays the function (clarification, 2026-10-28).** Packaging a component into one object does not change what is verified.
- Every member compiles as a global subprogram. Its argument contracts (kfunc-style, approved 2026-10-12) let the verifier check it once, by itself, cached by content.
- An entry program is the entry function itself, or a direct call into it.
- Verification cost therefore grows with the number of functions, not with the size of a component.
- Static subprograms, which are verified again in each caller's context, are a fallback for functions that cannot yet be verified alone. They are counted, and they are reduced through contracts, option B and hybrid access.
