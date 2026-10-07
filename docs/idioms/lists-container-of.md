# Lists and container-of

## Verifier-native form

Carry the source relation between an enclosing object `T` and its member
at constant offset `o`. For member pointer `m`, preserve the original
address `(char *)m - o`. When a complete compiled caller constructs `T`,
retain its region capability through member borrows and direct BPF calls.
The stock verifier then follows accesses before the member while they remain
inside that actual enclosing region; no cast is needed. BTF validates the
embedding, while construction supplies extent and lifetime.

For other compatible reads, a possible contract is the stock
`bpf_rdonly_cast` contract: an untrusted BTF-typed read pointer, not a
reference or write authority. The compiler must already prove the live
enclosing allocation through a constructor, typed argument or owner export.
BTF embedding alone is not that proof.

Keep raw pointers for NULL, sentinel and equality tests. Never dereference
a container view from a list-head sentinel. Use libbpf's C API and LLVM
DI/SSA facts to validate the exact embedding and live layout version.
PHIs require compatible allocation/lifetime contracts on every edge.
Do not infer an allocation from an offset or unrelated lexical return type.

List predicates retain source `next`/`prev` loads, empty-list branches,
singularity comparisons and `READ_ONCE`. Traversal retains `(head, current,
next)`, source order and termination. An iterator is equivalent only if its
objects, order, mutation and protection match. Stock `bpf_list_*` owns a
specific graph; it does not implement arbitrary Linux `list_head`. Task,
CSS and VMA iterators also have specific contracts.

Bounded loops need source-proven bounds. Otherwise compiled bounded steps
retain cursors and resume until source termination, without truncation or
losing synchronization. The step runtime and iterator are compiled code.

## Compiler and runtime responsibilities

C++ passes preserve provenance, derive views and sentinel guards, and link
all source callees. The existing source-return carrier records an actual
direct-call SSA result's complete struct-pointer return type in caller scope
before inlining. It adds debug facts, not executable instructions or pointer
authority. The late consumer still validates BTF and the object relation.

The owner supplies constructors, link updates, removal and lifetime exports.
Other components use its exports or fixed layout prefix. The compiled
runtime provides epochs and resumable execution, not arbitrary data
lifetime. Field stores, locks and reclamation require the effect designs;
hardware effects use KOperations.

## Soundness and limits

The view leaves the address unchanged and reads the same live bytes under
the same synchronization. Fault substitution cannot repair an invalid
fixture. Every traversal advance must preserve the live-node invariant;
termination and protection across steps remain separate obligations.

Ambiguous embeddings, dynamic offsets, array/pointer members, unknown
allocation/lifetime, writable lists and concurrent reclamation remain
unresolved. The return carrier excludes incomplete DI, non-struct returns,
indirect/musttail calls and nondefault address spaces. Early frontend
inlining can erase a view before the pass runs.

## Closure pilots

Start with real cohort functions `is_mergeable_anon_vma` and
`reusable_anon_vma`, whose predicate closures are small. Exercise empty,
singleton and multi-node lists, NULL/non-NULL identities, both merge
directions and compatibility failures using actual layouts. Preserve the
volatile pointer load. This subset proves neither traversal nor container
conversion.

`pid_delete_dentry` and `memfd_check_seals_mmap` need complete closures and
owner-created enclosing objects. The latter's mutable `vm_flags_t *` output
requires separate extent/write authority; an enclosing read cast cannot
supply it. Those two enclosing-read candidates have no paired container
closure proof yet.
[Evidence](../../experiments/v-verifier/STATUS.md).

The [first source-closure test](../../experiments/v-verifier/TYPE-CLOSURE-LISTS.md)
admits and executes both predicate functions: **2 admitted / 2 running,
768 cases / zero differences** against their original native source bodies
in a separate four-vCPU guest. Their complete source closures contain no
external dependencies. Fixture scope and failed controls are explicit in
the report. These predicates prove neither traversal nor container-of.

The [container callback test](../../experiments/v-verifier/TYPE-CLOSURE-CONTAINERS.md)
executes `free_vmap_area_rb_augment_cb_rotate` and
`__anon_vma_interval_tree_augment_rotate`: **2 admitted / 2 running,
2,048 cases and full-width post-states / zero differences**. Their original
-16/-32 byte enclosing conversions remain, with whole objects and child
borrows supplied by complete compiled callers. Both original bodies also
pass admission on the canonical image. This proves the known-region,
private-metadata subset. General BTF-only casts, traversal, shared-object
lifetime and concurrent MM reclamation remain unproven; no broad rollout
is authorized.
