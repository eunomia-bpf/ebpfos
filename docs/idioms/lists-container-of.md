# Lists and container-of

## Verifier-native form

For a member pointer `m` at constant native offset `o` in record `T`, retain
the source address `p = (char *)m - o`. Emit `bpf_rdonly_cast(p, BTF_ID(T))`
only for reads through a source-proven enclosing view. This produces
`PTR_TO_BTF_ID | PTR_UNTRUSTED`, not a reference or a writable object.
Keep raw pointers for null tests, sentinel comparisons, stores and returns.
The [stock cast implementation](../../kernel/kernel/bpf/verifier.c) requires
a struct or void ID and does not carry ownership or trust across the cast.

LLVM must preserve the source pointee/member relation before inlining and
byte-GEP canonicalization erase it. Recover it from exact-image BTF and
validated DI/native storage graphs when still available; do not infer an
allocation from a byte offset or a debug scope's return type alone. PHIs
require compatible storage contracts on every incoming path; null and
sentinel values must remain distinct from enclosing objects. In particular,
`container_of(head, T, member)` must not be dereferenced on a sentinel edge.

For traversal, model `(head, current, next)` explicitly, retain ordering and
source loads, and keep the termination test on the raw member pointer.
A bounded loop needs a bound independently proved from the source contract.
Existing open-coded iterators can replace a traversal only if they enumerate
the same objects, in the same order and under the same protection. Stock
`bpf_list_*` operates on BPF-owned graph nodes; it is not an iterator over an
arbitrary native `list_head`. The stock task/CSS/VMA iterators are specific
APIs, not interchangeable with every Linux list.

An unbounded arbitrary native list therefore has no general implemented
iterator mapping here. The architecture's alternative is a bounded-step
compiler split plus L1 re-entry, with cursor/state and scope continuity.
Finishing one step is not permission to drop a caller's lock or RCU scope.
No iteration is silently truncated and no source mutation is moved across
an iterator advance.

The smaller native-list predicate subset needs no iterator. Preserve
`list_empty`/`list_is_singular` as the original typed `next`/`prev` loads and
pointer comparisons against the embedded head. Keep the empty-list branch
before the singularity comparison and preserve any source `READ_ONCE` load.
This establishes neither traversal termination nor an enclosing allocation.

## Compiler and L1

The C++ compiler produces typed addresses, sentinel branches, loop/cursor
state, step boundaries and contracts. It preserves `READ_ONCE`, volatile,
atomics and source mutation order. L1 provides the ordinary typed entry,
epoch lease and eventual resumable step re-entry. Field writes and lifetime
services must follow U's effect designs. A read cast cannot grant those
permissions. There is no per-list kernel hook or native traversal substituted
for the compiled body.

## Soundness and limits

A constant member embedding and complete native layout establish the read
address and type; the cast leaves the numerical address unchanged. Native
caller/source contracts must establish that the enclosing allocation exists.
BTF alone cannot establish that allocation or synchronization. Untrusted
stock BTF reads are fault-tolerant; fault substitution is not a semantic
replacement for a native access to an invalid object. Equality is claimed
only for source-valid states, with the same lifetimes and guards.

For loops, induction requires that every next link belongs to the same
native node contract and that source synchronization prevents invalidation.
Termination is a separate obligation. Recovering one link's type does not
prove a list is acyclic or has a finite verifier-visible bound. Dynamic
negative offsets, incompatible union alternatives, absent enclosing evidence,
write authority and lock/RCU continuity remain limits.

## Real pilots

Current-pin targets: `pid_delete_dentry` (proc-inode container read),
`insert_vmap_area` (tree container reads and writes), `reusable_anon_vma`
(native list singularity predicate). The last is a limited read/predicate
pilot and cannot establish traversal or negative-offset recovery. The first
two deliberately expose missing enclosing evidence and write authority.
See [pilot status](README.md); rejected pilots are not proof or rollout
approval.

**Pilot result: 3 built / 1 admitted / 0 running.** The admitted list
predicate is not a traversal or enclosing-conversion proof. The complete
list/container design remains unproven.

## Completed native-list predicate pilots

`is_mergeable_anon_vma` and `reusable_anon_vma` run their original bodies in
the isolated matching-source 2d3e88d9f image. Both are freshly stock admitted
and bound. The default BusyBox workload receives **5 / 14** compiled calls;
the focused split/merge/fork/fault workload receives **425 / 250**, with zero
fallbacks and native-equal output in four-vCPU KVM. This proves the typed
native-list predicate subset on two real functions. There is no traversal,
negative-offset conversion or writable-list proof here.

The [report](../../experiments/v-verifier/LIST-PREDICATE-PILOTS.md) retains
the initial failed bindings, the generic Kbuild cache repair and both
workloads. `pid_delete_dentry` and `insert_vmap_area` remain failed container
diagnostics from the preceding step; their full design is still unproven.

## Preserving actual source return values before inlining

The pilot-only C++ pass `ebpfos-source-return-types` runs at the native
frontend's pipeline start. For a direct LLVM call whose source prototype
returns a complete struct pointer, it carries that **call's actual SSA result**
as a caller-scoped artificial `llvm.dbg.value` with the source return type.
Ordinary inlining and address simplification can then preserve the view as
an offset expression. Caller scope matters: a view in the callee's return
scope is discarded by ordinary dead-debug elimination once that scope ends.
Existing retained parameter/local nodes are merged, never replaced.

The producer adds no executable instructions, casts, pointer trust or BTF
numeric IDs. The late C++ container consumer still requires the actual-image
BTF storage graph, a typed native child root, and an exact constant embedded
member path before emitting a read-only cast. This binds an actual source
value to its declared type; it does not guess from the lexical scope of an
unrelated instruction. Stores, returned raw addresses, guards and sentinel
comparisons retain their original operands.

Missing/incomplete DI, indirect calls, non-struct returns, non-default
address spaces and helpers already inlined before this pass remain limits.
Clang's early treatment of `always_inline` can erase a return before the
pipeline starts. A captured type proves neither allocation nor lifetime;
caller/source contracts must still provide those, and nullable/sentinel
paths must still be guarded. No RCU, per-CPU, writable or reference authority
is carried by this debug view. Whole-function KVM pilots determine whether
all other idioms are handled before any rollout.

The [return-view pilots](../../experiments/v-verifier/SOURCE-RETURN-CONTAINER-PILOTS.md)
recover one enclosing read in each of `pid_delete_dentry` and
`memfd_check_seals_mmap`. The first moves from a stock negative-offset rejection
to admission and **37 in-place compiled calls / zero fallbacks / native-equal
output** in four-vCPU KVM. The second still fails on the native
`shmem_mapping` call. **1 admitted / 1 running of two** does not meet the paired
container proof threshold. This is no traversal, write or lifetime proof.
