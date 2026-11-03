# Late-binding rule objects

`kernel_rule.c` loads a verified rule program, creates its `bpf_link`, and
updates the program with optional compare-and-replace. Detach or last close
removes the rule. Pinning and inspection use the existing BPF interfaces.
The kernel implementation is `kernel/kernel/ebpfos/kernel_rule.c`.

A rule reads a read-only context of scalar identities and returns a prepared
set ID: zero or an unlisted ID is the empty set, and ID `i` selects entry
`i-1`. A set contains generated operations maps and optional syscall graphs.
For a syscall graph, `function_btf_ids` points to `bpf_kernel_rule_function`
records containing the target BTF source, function ID and program FD; a zero
BTF source denotes vmlinux and `function_prog_fds` is zero. The existing
entry ABI checks admit the complete graph; syscall roots fill the task table and ordinary
stock function entries use the existing text view. `bpf` itself cannot be
replaced. Private members are republished through their holders. Versions
have no cgroup or object attachment. Alternative sets within one rule may
replace the same table. `rt_kernel_rule_link` takes an additional cgroup FD:
zero creates a global rule, and a cgroup-v2 directory FD bounds the rule to
that subtree. The kernel retains and enforces the scope during cold resolution,
independently of the program, and preserves it across policy updates. Separate
rules may share table or function bindings in disjoint cgroup subtrees. An
overlap in equal, ancestor/descendant or global scopes refuses with `EBUSY`
before publication. This preserves the existing L4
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
When a shared owner admits another originating operation, it uses
`cache_quiescent_inherit` at that same quiet boundary, under its existing
exclusion. Different inherited choices install the prepared table or member
without running a rule. Equivalent choices retain the pointer. A subsequent
operation with no origin rearms the object's own resolver. This handoff also
applies within one epoch; an epoch comparison alone misses changes of origin.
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
rule link whose `target_fd` is that cgroup directory. It reads the directory's
identity, then closes the policy program FD after creating the link. No cgroup FD is supplied as a version's
attachment target. `rt_cgroup_rule_program` can instead return a program
selecting another prepared set for `BPF_LINK_UPDATE`.

The old L3 cgroup publisher is removed. Its reserved attachment opcode refuses
with `EOPNOTSUPP`. The image loader and component library create rule links for
their cgroup selections. The existing operations creation interfaces resolve
an object-only rule in their own context when there is no enclosing task
decision. Their allocation failures propagate to the owner.

Execution coverage uses an owner with an existing operation mutex and a
declared quiet boundary. Its NET_RX NAPI callback queues work, which queues a
timer, carrying the same decision through all three existing callback slots.
Removing the rule before execution preserves that decision; a later operation
uses the original bodies. Orphans resolve from their own context. A shared
generated table exercises member-slot invalidation.

`test_shared_pointer_operation_consistency` covers the former same-epoch
failure. A peer caches Native; a selected syscall then reaches that same object
inside its operation. The owner hands off under its existing mutex, and
concurrent Native/canary callers retain their respective choices. There is no
new lock or choice check in the cached method call.

File opens cache the choice in `file->f_op`, separately from the shared inode.
Socket creation and accept cache it in `socket->ops`, separately from protocol
state. Object predicates receive the actual file or socket handle identity.
Accept starts from the listener's original table and resolves the
accepting operation's choice after the protocol has created the new socket,
before publishing the handle. The listener retains its own table and lease.
Open propagates rule-resolution failures instead of silently publishing an
unselected handle. Cached read, fsync, send, receive and mmap dispatch sites
are unchanged. Passing or duplicating a descriptor shares that handle and
its choice; it does not create another binding. Removing a rule affects new
handles; with no other selection, they are Native. Existing handles retain
their choices and code leases through release. Shared inode, address-space
and superblock methods keep their own owner protocols; a handle choice does
not rewrite those shared pointers.

These are runtime binding protocols, not complete Linux lifetime admission.
Owners adopting the quiet-boundary cache must supply exclusion and a genuine
no-operation-in-flight boundary; the API does not manufacture either. Other
shared inode/socket/scheduler owners and automatic work/timer/bio registration
require their own source lifetime and compiler admission before adopting that
protocol; unchanged owners remain on their existing Native path. The scalar
`process_subtree` field identifies the immediate parent; use the context query
for arbitrary process ancestry.
