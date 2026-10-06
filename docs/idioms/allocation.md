# Allocation, free and ownership transfer: verifier-native design

Status: design draft; pilot counts below are untested. Census ranking is
pending M2. The previous e8e sample has 76 first-denial rows for pointer-result
lifetime; this combines allocation and borrowed lookup results and is not an
allocation census.

## Representation

A native allocation returns its exact BTF object type with
`KF_ACQUIRE | KF_RET_NULL`; an operation that frees or transfers it consumes
that reference with `KF_RELEASE`. Null follows the source allocation's error
path. Ownership is separate from pointer validity: a trusted borrowed pointer
does not carry a reference that a release operation may consume.

A transfer into an existing kernel structure must be an explicit operation:

```
owned object -> consuming transfer -> kernel-owned slot
kernel-owned slot -> take operation -> owned object
owned object -> consuming free -> no live object
```

A raw pointer store is not a transfer. Standard release tracking invalidates
BPF aliases, but L1 must actually retain the object's allocation/reference in
the destination. Typed native slots cannot be replaced by BPF map kptrs when
native code still accesses the original layout.

## L1 versus compiler

L1 supplies native allocation/free operations and a typed ownership-slot
primitive driven by compiler-emitted field/type/ownership tables. The table
identifies the actual destination, referent type, publication ordering,
synchronization and destruction contract. A generated typed entry validates
arguments through ordinary upstream BTF checking. There are no subsystem
special cases, integer pointer tokens or arbitrary writable destinations.

The C++ compiler emits object acquisition, initialization, failure cleanup,
consuming publication and subsequent take/free operations. It retains the
allocator's flags, cache, size, alignment, zeroing, charging and error semantics.
It uses M3's field ownership information plus an analysis of transfers and
destruction; a field's writer identity alone does not establish ownership.

A consuming operation must consume on **every** runtime outcome. For a
conditional insertion, either prove the published call cannot fail after its
preconditions, or use a consuming operation that returns the object/receipt
on failure as a fresh acquired reference. The existing stock combination
`KF_ACQUIRE | KF_RET_NULL | KF_RELEASE` is exemplified by
`bpf_ct_insert_entry`, which frees its input on failure and returns a new
owned reference on success. An API that retains its input on failure needs
a different contract: consume the input on both outcomes, return it as a
fresh acquired reference on failure, and return null on successful transfer
(with a separate, typed status if the source needs it). This is a proposed
L1 operation, not an assertion that the netfilter API implements it. Do not mark a bool-returning, sometimes-consuming native function
`KF_RELEASE`: the verifier releases unconditionally.

A slot replacement additionally has to return or destroy the old owner.
Taking requires a synchronized removal, not a borrowed load relabelled as
acquired. RCU removal must retain the native grace-period/destruction rules.

## Soundness obligations

1. Each successful allocation creates exactly the native resource and one
   BPF ownership reference; each failure creates neither.
2. Every exit frees, transfers or returns each owned resource through an
   entry contract the caller can satisfy. Borrowed pointers cannot be freed.
3. Transfer consumes the BPF reference while establishing exactly one owner
   in the real native structure, with its matching lifetime/destructor.
4. Taking removes that owner atomically under the required synchronization
   and creates one acquired reference. Reading a slot creates no ownership.
5. All program aliases become unusable after consumption; no unchecked field
   write can recreate authority. Field type, bounds and ownership are checked.
6. Publication and reclamation preserve the original memory-ordering and
   RCU/lock requirements. No additional fallible reservation is hidden in a
   formerly infallible operation.

These are resource- and memory-safety obligations, not proof that arbitrary
Linux ownership patterns have been automatically recognized.

## Pilot plan and present limits

Candidates: `anon_pipe_put_page`, `anon_pipe_buf_release`, `fd_install`.
They are real cohort functions; they exercise cached-page transfer, release
from an owning buffer and publication into a file-descriptor table. They do
not yet form a proven pilot set. Allocation producers and cleanup callers
must be linked where ownership crosses these entry boundaries.

| Design written | Candidate functions | Admitted with this design | Running with this design |
|---|---|---:|---:|
| yes, draft | three above | 0, untested | 0, untested |

The pipe code retains a page in `tmp_page` or calls `put_page`. Its buffer
release reads `buf->page` without clearing that field; the owning validity
state is in the caller's protocol. Clearing the field to imitate a BPF kptr
would change source behavior. The compiler must link that protocol and prove
when the stale pointer ceases to be usable before lowering the transfer.

`fd_install` documents consumption but its `FMODE_BACKING` warning branch
returns without publication. A faithful transform cannot label that entire
native function unconditionally consuming. A pilot must establish the
constructor/caller precondition or retain and analyze the warning branch.
It also requires RCU, the resize slowpath's spin lock and typed field writes.

Current native pointer-return entries do not universally support owning
returns. Do not discard an owned pointer and return scalar zero to obtain an
admission. The native return handoff needs a matching verified ownership
contract before producer functions may run in place.

Four-vCPU KVM pilots must exercise allocation failure, transfer and free,
compare the native output, and report actual substituted invocation counts.
Verifier diagnostics must reject double consumption, missing cleanup and
post-transfer alias access. A unit testing only allocation/free is not proof
of kernel-structure transfer.

## Pinned implementation evidence

BTF flags: `kernel/include/linux/btf.h`. Release and acquired return handling:
`kernel/kernel/bpf/verifier.c:check_kfunc_call`. Consuming/acquiring example:
`kernel/net/netfilter/nf_conntrack_bpf.c:bpf_ct_insert_entry`.
Pilot source: `fs/pipe.c` and `fs/file.c`, at the matching canonical pin.

The initial M2 raw census labels 74 functions with allocation candidates.
This is own-body incidence, not predicted admission gain, and excludes
callee-effect allocation labels unless also detected in the root.

Investigate ownership after the locking/reference interfaces are settled.
M2's conditional sequence separates free (53 more candidate-covered
functions), native allocation/per-CPU effects (53), and allocation/escape
plus native reference effects (49). These are dependent coverage bundles,
not allocator-only predicted gains. Transfer pilots also need synchronization
and field authority; allocation/free-only pilots cannot establish transfer.
