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
[Evidence](../../../experiments/v-verifier/STATUS.md).

The [first source-closure test](../../../experiments/v-verifier/TYPE-CLOSURE-LISTS.md)
admits and executes both predicate functions: **2 admitted / 2 running,
768 cases / zero differences** against their original native source bodies
in a separate four-vCPU guest. Their complete source closures contain no
external dependencies. Fixture scope and failed controls are explicit in
the report. These predicates prove neither traversal nor container-of.

The [container callback test](../../../experiments/v-verifier/TYPE-CLOSURE-CONTAINERS.md)
executes `free_vmap_area_rb_augment_cb_rotate` and
`__anon_vma_interval_tree_augment_rotate`: **2 admitted / 2 running,
2,048 cases and full-width post-states / zero differences**. Their original
-16/-32 byte enclosing conversions remain, with whole objects and child
borrows supplied by complete compiled callers. Both original bodies also
pass admission on the canonical image. This proves the known-region,
private-metadata subset. General BTF-only casts, traversal, shared-object
lifetime and concurrent MM reclamation remain unproven; no broad rollout
is authorized.

## Bounded record cursors and private copies

A contiguous record cursor is a distinct traversal subset, not a Linux
`list_head` iterator. Preserve the source buffer header and its actual
flexible-tail allocation, cursor, length decoder, timestamp checks and
termination conditions. A decoder's BTF header size does not establish the
backing extent, nor does a four-byte C load make an arbitrary scalar cursor
aligned in verifier state. Caller construction must retain the complete
allocation through every source call. Replacing a cursor with a masked offset
would change malformed-record behavior and is not this design.

For private iterator output, retain the source's persistent buffer pointer,
capacity check, copied bytes, cursor/cache state, errors and reset path.
The nonvolatile LLVM `memcpy` intrinsic may become an explicit scalar loop
using LLVM's standard memory-intrinsic expansion. The loop copies exactly the
original length, including zero; it adds no length cap or admission check.
Nonoverlap remains the source intrinsic's precondition. Volatile and atomic
transfers are outside this pilot lowering. Every generated load, store and
backedge remains visible to stock verification, with bounds supplied by the
original source and complete caller. No opaque native copy service is used.

The x86 source's empty inline-assembly barriers retain their compiler memory
clobber and side effects. Only unused x86 flag clobbers are removed from that
empty statement's target constraints. Hardware fences and nonempty assembly
are separate operations and cannot use this rule. The x86 KVM pilot establishes
no memory-order mapping for another architecture or a concurrent producer.

`rb_validate_buffer` and `rb_iter_head_event` have small complete source
closures sharing `rb_event_length`. Their fixtures use exact source BTF and
private initialized record pages; the iterator output is persistent test-owned
storage so returned pointers compare object identity. No owner-construction
export exists in these selected closures. A separately run native source
oracle uses the same logical objects and records. Test every accessed or mutable field,
all input/output backing bytes, cache hits, copy/reset paths and fault-format
returns. Live producer publication, page replacement, user-visible streams
and shared lifetime remain separate obligations.

The first validator closure compiles, but rejects at a variable-offset stack
read: **0 newly admitted / 0 running**. Its native oracle completes 1,024
cases; there is no paired execution. The verifier cannot retain the cursor's
four-byte alignment from the variable decoder result. No source check is
removed and no alignment fact is manufactured. This failure keeps general
record traversal open. [Report](../../../experiments/v-verifier/TYPE-CLOSURE-RECORDS.md).

The iterator passes with its original decoder in the 96-byte source / 64-byte
output caller context: **one new admitted/running function, 1,024 paired
returns and forty-word post-states, zero differences**. The exact object also
passes canonical stock admission with every body retained. A real smaller
64-byte source allocation remains a rejected control; the compiler has not
recovered that context's head/length/commit relation. This is bounded single
record lookup/copy, not a complete traversal or concurrent ring-buffer proof.

## Traversal returns are a separate capability obligation

The [postorder tree experiment](../../../experiments/v-verifier/TYPE-CLOSURE-TREES.md)
selects the complete original `rb_first_postorder` and `rb_next_postorder`
closures. Each has one source IR body, including its inlined traversal
helper, and no external storage or callees. Private whole-node fixtures
supply acyclic child graphs; they do not prove red-black balancing,
concurrent mutation or reclamation. No constructor export is present in
these selected closures.

A direct BPF call may consume its caller's stack-backed object, but the
stock verifier rejects returning even that caller-owned stack pointer.
An output parameter is not a repair: storing a stack pointer into a caller's
stack frame also rejects. BTF, correct alignment and a live enclosing object
do not remove either restriction. The rejected output-slot ABI prototype
was removed; no L1 pointer-return service is proposed.

Ordinary component-local inlining can avoid a call boundary while retaining
source loads and backedges. The [inlining pilot](../../../experiments/v-verifier/TYPE-CLOSURE-TREE-INLINING.md)
now admits and executes the complete original `rb_first_postorder` algorithm
inside its owning fixture: **256 paired returns and forty-word states, zero
differences** in separate four-vCPU guests. The exact object also passes stock
admission on the canonical image. Its child loads, branches and backedges
remain visible; no pointer-return service or algorithm rewrite is introduced.

The diagnostic C++ pipeline permits ordinary optimization instead of adding
an audit-only `noinline` to selected roots. It preserves explicit source
`noinline`. It also preserves the kernel's null-pointer semantics in the
fixture, removes an x86 red-zone codegen attribute only on the BPF clone, and
conservatively propagates the union of source builtin exclusions throughout
the test component. Removing source builtin exclusions would relax optimizer
assumptions; the pass only tightens them. LLVM's usual inlining legality and
cost model still decide whether to inline.

This is a private acyclic-child traversal proof, not a public pointer-return
contract, insertion/balancing, parent decoding or reclamation proof. The
inlined `rb_next_postorder` control still rejects at its original parent/color
mask. General traversal needs owner-produced capabilities, a sound encoded
parent relation and the source lifetime/synchronization contract.

The unchanged M2 checker requires measured roots to remain actual verified
subprograms. It rejects this pilot's coverage join because the first-node root
is inlined, despite actual source instruction scopes in the admitted fixture.
The diagnostic is therefore excluded from confirmed source-function totals;
five list/container/record functions remain counted. A successful inline
fixture does not imply admission of the separately callable source root.

The [private parent-word continuation](../../../experiments/v-verifier/TYPE-CLOSURE-PRIVATE-PARENTS.md)
now also admits and executes the complete original `rb_next_postorder`
algorithm: **256 paired inputs and forty-word states, zero differences**,
with exact-object canonical stock admission. The generic C++ compiler carries
an actual base beside each proved private encoded-word store and selects that
base on the same source address paths. The decoder's mask is lowered using
this static relation; source word stores, fields, NULL branches and traversal
backedges remain. See the [tag proof](tagged-pointers.md#decoded-bases-in-closed-private-word-slots).

The two tree algorithms now have 512 diagnostic paired inputs. Both roots
remain inlined and excluded by the unchanged coverage checker, so confirmed
list/container/record counts stay five. Constructors, balancing, shared
publication, public pointer returns and concurrent lifetime remain open.

The [expanded topology pilot](../../../experiments/v-verifier/TYPE-CLOSURE-TREE-TOPOLOGIES.md)
extends both complete original algorithms to four private topology banks:
**2,048 paired inputs and forty-word states, zero differences**, with
exact-object canonical stock admission. The successor now returns the
deepest sibling node through both left and right child paths. This is still
a bounded private graph subset, not arbitrary list traversal.

The source readonly contracts let LLVM fold the earlier fixtures' whole-word
equality flags. The expanded fixture instead makes four volatile eight-byte
observations of the original fields, with actual dependent equality flags in
final IR. All 8,192 executed flags match the saved complete words. A read-only
LLVM diagnostic rejects the archived constant-flag fixture. The compiler
preserves these observations and the original source stores; a proved private
RAM read is not an unknown writer. No runtime check controls admission.

The four successful recorded tree selections now have 2,560 diagnostic paired
inputs across two unique original algorithms. Their measured roots remain
inlined, with no root replay supplied to the coverage join; confirmed
list/container/record counts remain five. The initial expanded readonly
inspection runs are archived separately and superseded for byte observation.

The [source-constructor pilot](../../../experiments/v-verifier/TYPE-CLOSURE-BITFIELD-UPDATES.md)
adds `kset_init` as a diagnostic: **1,024 paired cases, zero differences**.
The original export creates both private self-linked lists. Ordinary LLVM
inlining keeps its four volatile pointer stores in the allocating frame;
ten volatile pointer observations retain actual identity comparisons.
The separate-callee control fails the stock prohibition on spilling stack
pointers into a caller's frame. Both exact-object canonical admission and
four-vCPU execution succeed for the inlined closure, but the unchanged join
excludes its source root. Confirmed list/container/record coverage remains
five. This proves construction of private empty lists, not traversal,
registration, allocation or concurrent ownership.

The [ordered segmented-list counter closure](../../../experiments/v-verifier/TYPE-CLOSURE-RCU-FENCES.md)
retains named `rcu_segcblist_init` and `rcu_segcblist_add_len` exports. They
construct private full-layout map-backed list fields and perform the source's
signed count changes with both full barriers preserved. The stock verifier
admits the complete group; 2,048 paired KVM returns and forty-word states
match separate native Linux source execution. Exact-object canonical
admission and the unchanged source/body/execution join pass. This adds two
confirmed list functions, for seven in this idiom. Reloaded pointer fields
are only observed by identity, never dereferenced. Callback population,
traversal from those fields, RCU read-side lifetime and reclamation are open.

The [checked enclosing-argument candidate/CSV](../../../experiments/v-verifier/CONTAINER-ARGUMENTS-20261012.md) carries source embedded-member views across compiled global boundaries as an enclosing BTF type plus exact incoming offset. Three rbtree/interval-tree rotate callbacks receive six contracts; the already admitted range callback keeps its sufficient existing ABI. No pointer cast is inserted, and propagation's loop/parent provenance remains unresolved. Original gains await WK.
