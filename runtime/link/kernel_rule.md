# Late-binding rule objects

`kernel_rule.c` loads a verified rule program, creates its `bpf_link`, and
updates the program with optional compare-and-replace. Detach or last close
removes the rule. Pinning and inspection use the existing BPF interfaces.
The kernel implementation is `kernel/kernel/ebpfos/kernel_rule.c`.

A rule reads a read-only context of scalar identities and returns a prepared
set ID: zero or an unlisted ID is the empty set, and ID `i` selects entry
`i-1`. A set contains generated operations maps and optional syscall graphs.
For a syscall graph, `function_btf_ids` names actual vmlinux functions and
`function_prog_fds` supplies their versions. The existing entry ABI checks
admit the complete graph; its syscall roots fill the task table. `bpf` itself
cannot be replaced. A graph with no syscall root refuses. Versions
have no cgroup or object attachment. Alternative sets within one rule may
replace the same table. Separate rules own disjoint tables; an overlapping
rule refuses with `EBUSY` before publication. Syscall roots have the same
exclusive ownership across rules. This preserves the existing L4
whole-table ownership limit; selected fields can be combined in one map.
There are at most 32 prepared sets per rule. Updating the program keeps these
sets and advances the epoch; creating or removing a rule advances it too.
Rule programs have no classic helpers or map inputs. External BTF data
refuses at link time. The verifier admits only the read-only context kfuncs
`bpf_kernel_rule_task_under(ctx, root)` and
`bpf_kernel_rule_cgroup_under(ctx, root)`; every other kfunc refuses. Both
queries use the supplied operation's identity, including when it differs
from the worker executing the resolver. Rules cannot use the trusted load
path. Process roots use global process IDs, like the context's task identity.

The kernel's decision record retains the exact rule generations and their
tables. A caller resolves once at its outer operation boundary, passes that
decision to inner bindings, and gives queued work a retained reference.
Queued callbacks can finish after update or detach. Work without a source
operation can resolve in its own context using `GFP_ATOMIC`.

`ebpfos_rule_cache` writes an owner's existing table pointer. Its initial
value is a table of typed resolver methods supplied by that owner. The first
method resolves and stores the selected table; subsequent calls use the
ordinary indirect call. The caller must hold its existing publication lock.
`cache_init_member` instead writes one admitted table member directly into a
typed callback or generated-table slot. The member offset is a constant from
the generated owner; the original table's BTF checks already admit its type.
The workqueue and timer call instructions need no wrapper or epoch check.
At a boundary with no operation in flight, `cache_quiescent` restores the
resolver table if the epoch changed. It does no work on ordinary calls.
The owner supplies the operation context at resolution; its object identity
and sampling hash stay stable across re-resolution.

The x64 task table uses typed first-use resolver entries. Updating or removing
a rule, moving a task between cgroups, replacing its namespaces, or changing
its ancestry requests invalidation at return to user mode. Reparenting also
invalidates descendants whose immediate parent did not change. Fork starts with a
resolver for the child's context. Cached calls use the existing task table
lookup. An active syscall graph retains the complete decision, which inner
bindings can obtain through `ebpfos_task_rule_decision()`. The existing
operations lookup and reserve/resolve interfaces inherit that decision.
Object-only rules resolve at their object binding instead of retaining a
task choice. Fork always starts with a resolver, including a child allocated
while publication is scanning the process list.

`cgroup_rule.c` constructs a verified cgroup-ancestry predicate and an ordinary
rule link. It reads the cgroup directory's identity, then closes the policy
program FD after creating the link. No cgroup FD is supplied as a version's
attachment target. `rt_cgroup_rule_program` can instead return a program
selecting another prepared set for `BPF_LINK_UPDATE`.

The old L3 cgroup publisher is removed. Its reserved attachment opcode refuses
with `EOPNOTSUPP`. The image loader and component library create rule links for
their cgroup selections. The existing operations creation interfaces resolve
an object-only rule in their own context when there is no enclosing task
decision. Their allocation failures propagate to the owner.

General Linux object lifecycle coverage remains open.
The focused fixture supplies an operation mutex and an explicit safe
boundary, and passes its decision to actual NET_RX NAPI, workqueue and timer
callbacks. A shared generated table exercises member-slot invalidation.
Arbitrary file/inode/socket/scheduler objects, shared
and automatic work/timer/bio registration still need
their production integration. The scalar `process_subtree` field identifies the immediate
parent; use the context query for arbitrary process ancestry.
These limits keep L6 open in `docs/implementation.md`.

`test_shared_pointer_operation_consistency` is a failing KVM regression.
A peer resolves one shared object's method to Native. A task in the canary
then enters its selected syscall body, which calls that same object inside
the operation. The object still calls Native, even at a boundary in the same
rule epoch. One object pointer cannot simultaneously hold both tasks' chosen
entries. The operator has been asked whether such selections must refuse at
link time or require a separate arrangement for per-operation dispatch.
Neither restriction nor a different dispatch design is assumed here.
