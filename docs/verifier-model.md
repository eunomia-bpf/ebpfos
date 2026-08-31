# Upstream verifier expression model

This note tracks semantic differences that the eBPFOS compiler must express to
the upstream Linux BPF verifier. It does not define a project verifier and does
not authorize verifier or JIT policy changes in Linux.

## Boundary

Compiler-side changes may preserve source values in SSA, selectively inline an
identity-bound callsite, materialize an admitted typed arena root, split work at
a legal continuation point, or select an existing upstream BPF primitive. They
must preserve object lifetime, authority, ordering, and observable completion.
Sidecars authenticate those source-derived relations; Python only validates and
consumes them.

An upstream-verifier source change is a separate category. It requires a
minimal, workload-independent Linux bug or missing general execution primitive
that cannot be expressed with existing upstream interfaces. None of the raw
BusyBox failures through dev329 establishes such a bug. They match upstream
termination and eight-call-frame rules, so no verifier/JIT change is currently
justified.

## Loop classes

| Source loop | Valid compiler expression | What LLVM visibility cannot prove |
| --- | --- | --- |
| Statically bounded induction | Preserve the real induction, comparison, and bound in canonical BPF. | Nothing beyond the source bound; invented limits are not source semantics. |
| Data-structure traversal | Preserve pointer/null progress, exact ownership and lifetime, plus a real container/cardinality bound; otherwise use an applicable upstream finite iterator contract. | Selective inlining alone does not bound an unbounded list or protect an object whose lifetime can end concurrently. |
| Atomic or concurrency retry | Use a verifier-known atomic primitive when it has the same memory-order contract, or suspend and resume at a proven legal boundary while retaining exact work and object references. | The verifier does not infer termination from changing map-value fields, locks, or another CPU's eventual progress. |
| Event wait or long-lived service | End the current BPF invocation at a safe point and resume from a bound event/continuation identity. | A single verifier invocation cannot represent an indefinitely waiting or permanent service loop. |

Upstream Linux accepts statically bounded loops, finite `bpf_loop` contracts,
and supported open-coded iterators. It also enforces finite call depth and stack
use. These mechanisms do not make arbitrary shared-memory retry or wait loops
finite, and a mechanical yield is invalid while holding a lock, inside an RCU
read-side critical section, with IRQ/preemption state constrained, or in another
non-sleepable context.

## Current evidence and semantic gap

The LLVM provenance chain in `f0d172b`, `940fc12`, and `859ecd4` proves an exact
successor-owned `dentry -> inode` relation, exposes `sync_lazytime` and its
nested state update before BPF lowering, and keeps Python out of instruction
synthesis. Focused IR/BPF checks and actual image/request admission passed;
those are compiler evidence, not workload runtime proof.

Commit `f7e2b86` derives 59 `iput` retries from 69 source-CFG branches and the
upstream 4096-jump analysis budget. That number is an analysis budget, not a
Linux semantic bound. On exhaustion the transform returns while the last inode
reference remains live; it skips `atomic_dec_and_test`, `iput_final`, and
`evict`. This can prolong inode/resource lifetime, delay or prevent reclaim, and
change unlink and observable resource behavior. It is therefore diagnostic
verifier compatibility, not semantic equivalence, and cannot close BusyBox or
donor-retirement evidence.

The dev329 real 4-vCPU raw result in
`results/selfhost-busybox-dev329-upstream-jit/stdout.log` is a hard failure:
`the call stack of 9 frames is too deep`. Inlining the unique identity-bound
propagation-consumer callsite removed one real frame, but dev331 then proved the
next exact path still exceeded the upstream limit: BusyBox echo root through
`vfs_kern_mount`, `put_fs_context`, `dput`, `finish_dput`,
`dentry_unlink_inode`, `write_inode_now`, and `writeback_single_inode`, followed
by `inode_to_bdi`. The manifest's previous depth value omitted generated call
boundaries, so it was not sufficient runtime evidence.

The current compiler mapping follows the already authenticated mutable-object
parameter only across exact same-value direct arguments. It may inline a
callsite when the callee is a read-only, call-free pointer projection of that
parameter and has at most 16 source IR instructions. The cap is only a code-size
budget, not a semantic loop bound. The v22 sidecar records caller, callee,
callsite ordinal, tracked parameter, source instruction count, and budget, and
both consumers reject zero, duplicate, reordered, or oversized relations.
Focused IR-to-BPF checks and the dev333 real load-image/request generation found
three unique relations, removed the observed `writeback_single_inode` projection
call, and retained `native_fallback=0`. This is a compiler expression for the
unchanged upstream verifier; its KVM runtime result is still required.

Dev333 then exposed a distinct subprogram-return boundary: `inode_to_bdi`
returned the source pointer as a verifier scalar before `write_inode_now` read
`backing_dev_info.capabilities`. The compiler now emits a real upstream
`bpf_rdonly_cast` only when one exact direct return has a unique typed-struct
GEP and load-only uses. A store, escape, or competing type leaves the value
unchanged and therefore fail-closed. The sidecar binds the source call ordinal,
callee, object BTF identity and unique relocation symbol; the image and request
consumers authenticate every canonical-BPF relocation rather than predicting
LLVM's root-specific duplication count. Dev334 opt/llc and actual echo-root
generation pass with the target relation present and `native_fallback=0`;
runtime KVM evidence is still pending. No upstream verifier or JIT source was
changed for this mapping.

Dev334 cleared that scalar return and reached the next upstream rule in raw
4-vCPU KVM: `init_wait_var_entry` attempted to store a pointer derived from an
`evict` alloca into the caller's stack frame, which the verifier correctly
rejects across a BPF subprogram boundary. The v23 compiler mapping selectively
inlines a call only when argument zero is an exact caller alloca and the callee
is a bounded single-block initializer whose writes stay inside that parameter,
whose self-reference stores are explicit, and whose only calls are verified
KOperations. The sidecar binds the alloca extent, exact callsite, instruction
budget, self-reference count and effect; ambiguous or escaping shapes remain
unchanged. Dev335 whole-image opt/llc and echo-root admission pass with the
`evict` call removed and `native_fallback=0`; its KVM result is pending. This is
again compiler expression for the unchanged upstream verifier/JIT, not a Linux
policy change.

Dev336 cleared that stack-local initializer boundary, then raw 4-vCPU KVM
reached `__var_waitqueue`: canonical BPF tried to multiply a map-value pointer
by the `hash_ptr` constant, which the upstream verifier correctly rejected.
The source operation hashes the original successor virtual address, so the v24
compiler mapping now forms that same integer address as the exact arena-relative
pointer displacement plus the admitted runtime virtual base. Discovery is
limited to a pure, returned global-bucket calculation reached through an
already-proven mutable-object propagation chain; stack objects, ambiguous
chains, escapes, and impure consumers remain unchanged and fail closed.

The actual echo-root transform produced two distinct `struct.inode` relations:
the direct `evict` call and the nested `inode_bit_waitqueue` call. Each has a
unique source callsite, identity, arena-root symbol, and authenticated canonical
BPF relocation. Focused IR-to-BPF regression proves the ordinary pointer
subtraction and integer hash operations, rejects noncanonical reserved fields,
and includes a stack-negative case. Whole-image generation and request
admission pass with both relations, `unknown=0`, `native_fallback=0`, and zero
business-path donor entries. This is static compiler evidence only; a new real
4-vCPU KVM result is still required, and no upstream verifier/JIT source changed.

Correct retry continuation remains unimplemented. It must prove a safe suspend
point, retain the inode reference and exact pending operation, preserve lock,
atomic and memory-order semantics, avoid crossing RCU/IRQ/non-sleepable regions,
bind resumption to the same component epoch, and complete exactly once. Until
that exists, a later raw echo marker would expose more of the path but would not
make the `iput` mapping equivalent.

## Workload-relevant challenges

1. Pointer alias, extent, ownership, and lifetime: exact provenance and arena
   bounds are proven for the current dentry/inode relation; lifetime across a
   future asynchronous continuation is not.
2. SMP atomics, locks, memory ordering, and RCU: verified KOperation boundaries
   exist for privileged effects, but a general suspend/resume contract and its
   memory-order proof do not.
3. Blocking and context transitions: no generic compiler/runtime continuation
   for sleepable versus atomic contexts has yet passed KVM.
4. Whole-image calls: direct and indirect identities are admitted, but dev329
   proves call-depth planning still needs compiler-driven selective inlining;
   recursion and stack closure remain fail-closed.
5. Privileged IRQ/MMU/DMA effects and donor retirement: generated boundaries
   exist in earlier evidence, but they are not current BusyBox runtime proof and
   do not block echo before VFS/exec/write/exit continuity is real.

The shortest workload path remains echo, then immutable `/hello`, then the
combined shell command. `cat` additionally requires proven immutable file and
VFS lifetime; `sh` additionally exercises process/FD/wait and scheduler-facing
loops. Static admission never substitutes for their raw 4-vCPU business
markers.
