# Linking: dyn link in eBPF's own form

Linking, selection and versions use eBPF objects and tools for every
[program tier](staged-plan.md#program-tiers). The entry journal implements
these objects; its ioctl interface is replaced, not kept in parallel.

## Objects

| Concept | eBPF object | Notes |
|---|---|---|
| A version of one function | a program fd from `BPF_PROG_LOAD` | Verified eBPF versions are ordinary programs: verifier, JIT, BTF. A staged native version is loaded through the same call as a privileged program type whose body is native code built from source, together with its BTF. It is not verified, it is counted, and it disappears in the end state. |
| A component version | one BPF object (libbpf skeleton) | It holds one program per entry point, member functions as subprograms, and one operations-table object per implemented table. |
| Replacing functions in place | a new bpf_link type, entry replacement | `BPF_LINK_CREATE` takes the targets' BTF IDs (the native functions) and the program fds. One link may cover many targets, as `kprobe_multi` does; that is one transaction. |
| Switching versions | `BPF_LINK_UPDATE` | It swaps every target of the link atomically, which is the journal's generation switch. A layout change in an owned type runs the migration epoch inside the update ([shared-data.md](shared-data.md)). |
| Rolling back | detach (closing the last reference) | Every target returns to the original native code. Old code is retired only after the stack check. |
| Keeping a link without a process | pin in bpffs | |
| Per-process selection | a cgroup attachment of the link | Tasks in the cgroup use the selected versions at their syscall boundary and for objects they create. This replaces the separate per-task table. Interrupts and kernel threads use the global binding. |
| Per-object selection | an operations-table object in the style of struct_ops | Its type is generated automatically from the Linux structure's BTF (`file_operations`, `inode_operations`, `sched_class`, `proto`, …), so no interface is written by hand. An object resolves its table once at creation, from its creator's cgroup selection or the global one. |
| Inspection | bpftool | `bpftool prog`, `link` and `map` show every version, binding and table. Native versions are marked as staged. |

## Transaction and link-time checks

The journal in `kernel/kernel/ebpfos/function_entries.c` owns entry slots and
retained generations. Preparation checks every binding's BTF prototype and
ABI, execution context (sleepable, IRQ and RCU), program tier, differential
effects for changed versions, co-running shared-state compatibility,
link-unit completeness and owned layouts. Verified programs require their
verifier proof; trusted and native programs carry their stated trust.

One batched text update through the x86 text patcher or direct ftrace has one
visibility point. A failed preparation or update leaves or restores the
previous generation. Old code retires only when a stack check shows no frame
inside it. Layout updates follow [shared-data.md](shared-data.md).

The host checks live in `runtime/link/compatibility.py`, `source_checks.py`
and `link_units.py`; compiler effects live in `tools/componentizer/effects`.

## Cost

A call to a linked function is a direct jump at its entry, the same as before. Selection per cgroup and per object costs nothing per call: syscall dispatch and operations-table dispatch are already indirect in Linux, and the selected table is resolved at the task's syscall boundary or at object creation.

## Upstream shape

The entry-replacement link type, the cgroup attachment and the generated operations-table objects are generic and privileged. The native program type is a staged exception and is removed once every function has a verified version.

## Component entry coverage

[Components](components.md) defines the switch points. Internal members need
no separate entry patch, including their `notrace`, `noinstr` and inline code.

- **Entry without a NOP (`notrace`).** Build a patchable entry NOP in the
  link's own section, separate from ftrace's. Functions already traced have
  a five-byte NOP; only the remaining entries gain one.
- **`noinstr` entry.** Patch its known call sites under stop_machine while no
  CPU occupies the region, or switch it with its caller's link unit.
- **Init code.** Count freed `__init` text as boot only. Bootstrap can apply
  a boot-time link set before init calls run; it cannot relink freed text.
- **Cross-component inline copies.** Complete the link unit transitively
  through every caller holding a copy. Report holders that remain incomplete
  because they are init or `noinstr` code.
- **Per-process internal direct calls.** Include the private caller chain up
  to its syscall or operations-table binding point. This is the needed chain,
  not a private whole callee graph. Calls inside it stay direct; the cost is
  code size. Interrupts, softirqs and shared workers use the global binding;
  object work follows its object's binding.

Extra NOPs consume decode bandwidth and instruction-cache bytes even though
NOP execution needs no execution unit. Compare builds on syscall
microbenchmarks, a kernel compile and the evaluation workloads. If a hot
entry's cost is measurable, switch its call sites instead.

## Packaging and verification

One component version is one BPF object, with one program per entry point.
The entry program is the entry function or a direct call into it. Internal
members are reached by direct BPF-to-BPF calls; only entry points are linked.

The function remains the verification unit. Each member is a global
subprogram checked independently using kfunc-style argument contracts, with
verdicts cached by content. Packaging must not multiply proofs by component
size. Static subprograms checked in each caller's context are a counted
fallback to reduce through contracts, option B and hybrid access. This is the
target; current sharing and repeated-proof measurements are reported by
VUNIT, not assumed from the object packaging.
