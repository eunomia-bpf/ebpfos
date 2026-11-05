# Linking: dyn link in eBPF's own form

Linking, selection and versions use eBPF objects and tools for every
[program tier](staged-plan.md#program-tiers). The entry journal implements
these objects; its ioctl interface is replaced, not kept in parallel.

## Objects

| Concept | eBPF object | Notes |
|---|---|---|
| A version of one function | a program fd from `BPF_PROG_LOAD` | Verified eBPF versions are ordinary programs: verifier, JIT, BTF. A staged native version is loaded through the same call as a privileged program type whose body is native code built from source, together with its BTF. It is not verified, it is counted, and it disappears in the end state. |
| A component version | one BPF object (libbpf skeleton) | It holds one program per entry point, member functions as subprograms, and one operations-table object per implemented table. |
| Replacing functions in place | a new bpf_link type, entry replacement | `BPF_LINK_CREATE` takes the targets' BTF IDs (the functions in the running image) and the program fds. One link may cover many targets, as `kprobe_multi` does; that is one transaction. |
| Switching versions | `BPF_LINK_UPDATE` | It swaps every target of the link atomically, which is the journal's generation switch. A layout change in an owned type runs the migration epoch inside the update ([shared-data.md](shared-data.md)). |
| Rolling back | detach (closing the last reference) | Every target returns to its body before the link (the AOT body, or native code on the runtime path). Old code is retired only after the stack check. |
| Keeping a link without a process | pin in bpffs | |
| Selection | a binding rule, resolved late | A rule is a verified eBPF program that maps an operation's context (task, cgroup, process subtree, netns, object, sampling) to a set of versions. Versions are bound to nothing. At the first use of a binding point after a rule change, a resolver runs the rule once and writes the result into the view's kernel mapping (the default) or, with the owner-boundary handoff, into the pointer Linux already dispatches through. Binding points are derived automatically: every function entry, every function-pointer field and every operations-table pointer field in BTF, including the syscall entry and deferred-work function pointers. None is adopted by hand. The default mechanism is the per-view kernel mapping, which needs no cooperation from object owners; the owner-boundary handoff is an optional optimization. Later calls go there directly. Changing or removing a rule advances its epoch, and cached pointers fall back to the resolver at quiescent points. A logical operation resolves once, at its outermost binding point. Inner binding points and the deferred work it queues inherit that decision. A cgroup attachment is one way to write a rule. |
| Per-object selection | an operations-table object in the style of struct_ops | Its type is generated automatically from the Linux structure's BTF (`file_operations`, `inode_operations`, `sched_class`, `proto`, …), so no interface is written by hand. The rule resolves an object's table at its first use, and the table is cached in the object's operations pointer. Where Linux has a per-open handle (`struct file`, `struct socket`), the selected table is stored in the handle, so tasks that share the underlying inode or sock can run different versions of the handle's methods. |
| Inspection | bpftool | `bpftool prog`, `link` and `map` show every version, binding and table. Native versions are marked as staged. |

## Transaction and link-time checks

The journal in `kernel/kernel/ebpfos/function_entries.c` owns entry slots and
retained generations. The design has preparation check every binding's BTF
prototype and ABI, execution context (sleepable, IRQ and RCU), program tier,
differential effects for changed versions, co-running shared-state
compatibility, link-unit completeness and owned layouts. These checks are
pending and connected to nothing ([design.md](../design.md), Current state).
Today a verified program has only the stock verifier's acceptance, and trusted
and native programs carry their stated trust.

One batched text update through the x86 text patcher, at the existing ftrace
entry or call sites, has one visibility point. A failed preparation or update leaves or restores the
previous generation. Old code retires only when a stack check shows no frame
inside it. Layout updates follow [shared-data.md](shared-data.md).

What remains of the host checks and compiler effects is under `verifier/`
(`verifier/runtime/link`, `verifier/tools/componentizer/effects`), unconnected.

## Cost

A call to a linked function is a direct jump at its entry, the same as before. Selection by rule costs nothing per call: syscall dispatch and operations-table dispatch are already indirect in Linux, and the choice is resolved once per binding point and rule epoch, at first use.

## Upstream shape

The entry-replacement link type, the binding-rule link and the generated operations-table objects are generic and privileged. The native program type is a staged exception and is removed once every function has a verified version.

## Component entry coverage

[Components](components.md) defines the switch points. Internal members need
no separate entry patch, including their `notrace`, `noinstr` and inline code.

- **Entries.** Coverage is required at component entry points. Inline,
  `noinstr` and unpatchable functions are private members of each caller or
  holder; they never merge their callers ([components.md](components.md)).
- **Init code.** `__init` functions run as eBPF from the ahead-of-time image and are freed after boot as usual; they are not relinked.
- **Per-process internal direct calls.** Include the private caller chain up
  to its nearest binding point. This is the needed chain,
  not a private whole callee graph. Calls inside it stay direct; the cost is
  code size. Deferred work (softirq, workqueue, timer and I/O
  completion) carries the decision of the operation that queued it. Work
  with no originating operation is resolved by the rule from its own context.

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
