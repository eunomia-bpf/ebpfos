# A numeric counter or free call did not prove lifetime

Reference-count arithmetic and allocator API signatures do not establish object ownership, lifetime or safe publication. The calling protocol is part of the proof.

## What happened

[Allocation](../history/idioms/allocation.md) records pipe buffer stale fields whose validity comes from callers and `fd_install` warning paths without publication. [Reference-count design](../history/idioms/reference-counts.md) distinguishes numeric counter pilots from linked ownership transfer. The 2026-10-07–09 [U archive](../history/2026-10-10-u-imports-rounds.md) reports private sequential reference updates while general locking/heap ownership remains open. The earlier [arena free probe](../history/toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md) shows a void free return alone was insufficient.

On 2026-09-18 [809a5664](https://github.com/eunomia-bpf/ebpfos/commit/809a5664) found pointer-return forwarding chains being certified without a closed producer relation: a fixpoint reduced 414 labelled functions to 120. [717a91dd](https://github.com/eunomia-bpf/ebpfos/commit/717a91dd) then replaced an arbitrary depth-four search with a visited worklist, distinguished the source ZERO_SIZE_PTR sentinel from dereferenceable pointers, and bound records to call sites. Its remaining calls were still represented by stubs. The historical “owned” labels were not proof of live Linux object lifetime or execution of the allocator; current ownership requires the real producer/consumer/cleanup closure.

The [2026-10-06 archived allocation/reference designs](../history/2026-10-06-effect-idiom-transitional-notes.md#archived-allocationmd) make the unconditional release rule explicit: `KF_RELEASE` consumes on every outcome, so a sometimes-consuming bool-returning insertion is not a matching contract. `fd_install`'s `FMODE_BACKING` warning returns without publication; pipe buffer pointers may remain in fields whose usability is governed by callers. Clearing those fields or discarding owned returns to obtain admission changes source behavior. The proposed consume-and-return-on-failure protocol, caller precondition proof, replacement of an old owner, synchronized take and real last-put destruction all required complete protocols. These drafts recorded allocation/reference pilots as untested, not admitted or running. [0c18bf2c](https://github.com/eunomia-bpf/ebpfos/commit/0c18bf2c) preserves these distinctions; no result archive is claimed for unexecuted designs.

The earlier [September 8 allocation-forwarding control](https://github.com/eunomia-bpf/ebpfos/blob/8f500b62/results/source-allocation-forwarding-20260908-v79/README.md) illustrates the limited sound contract: a single-block source noalias wrapper computed arguments, made one direct pointer-return call and returned that exact value. LLVM always-inline transferred the existing noalias contract, while noinline, volatile/mutating, indirect/multiple-call and changed-return cases stayed untouched. Host execution used live cache sizes 17 then 33 and confirmed both actual reads reached the allocator; prepare_creds and alloc_fs_context then called slab_alloc_node directly. The report explicitly granted no allocation size, lifetime or writable-pointer authority and claimed no BusyBox admission. Inlining an actual forwarding body preserves its computation; it does not turn return attributes into a producer/alias/cleanup proof.

## Root cause

Inference: API pairing and counter equality were overbroad stand-ins for the state machine that governs all aliases and effects.

The October 6 21:58 UTC [whole locking design](https://github.com/eunomia-bpf/ebpfos/blob/0c18bf2cb459/docs/idioms/locking.md) also identifies an interface limit for consuming transitions: the proposed `spin_take(preempt_guard, lock)` used a referenced guard and a borrowed lock argument. A second independently owned argument needed a separate protocol. In the [matching kernel verifier](https://github.com/eunomia-bpf/ebpfos-linux/blob/2c61414cb93e23ad476df72c310c63d33e21f6c0/kernel/bpf/verifier.c), `check_kfunc_args` rejects a release kfunc when another argument already supplied `meta->ref_obj_id`, with `more than one arg with ref_obj_id`. This is source-inspected stock behavior, not an executed two-reference rejection by this review. Inference: two live resources cannot be combined into a consuming call merely because its C signature names both pointers.

## Options and trade-offs

Numeric leaf tests are cheap and useful but do not cover double consume, stale aliases or failed publication. Clearing stale source fields can simplify proof while changing Linux behavior. Compiling producers, consumers and all cleanup paths preserves source protocol at greater closure effort. Static lifetime/refcount facts must be established in the actual context; P3/P4/P5 needs more than a stock-safe integer decrement. Performance must include real ownership operations.

For the proposed transition, a borrowed lock plus one owned guard fits stock release tracking but requires the lock's lifetime from the actual source/caller contract. Splitting an operation that really consumes two owners requires intermediate states and complete failure cleanup, at more compiler effort; it must preserve Linux's ordering and ownership rather than manufacture an unchecked borrowed pointer. These are alternatives inferred from the [one-reference restriction](https://github.com/eunomia-bpf/ebpfos/blob/0c18bf2cb459/docs/idioms/locking.md), with no admission or performance result. Today's [compiled allocation/reference closure](../../docs/design.md) replaces the old native services; the approved typed-store rule does not authorize weakening release tracking.

## Decision and rule location

[Design Verification and Safety](../../docs/design.md) and the allocation/reference idioms own lifetime obligations; no native acquire/free service substitutes for compiled policy.

## Notice it early

Enumerate successful, failed and warning paths, alias holders and paired cleanup. Count lifetime proof separately from numeric counter execution.

At each proposed consuming call, enumerate actual verifier reference IDs as well as pointer types. Check whether it needs one or multiple owned arguments and whether a nominally borrowed argument remains live through the call. The [October 6 design](https://github.com/eunomia-bpf/ebpfos/blob/0c18bf2cb459/docs/idioms/locking.md) left the multiple-owner protocol unsupported rather than claiming its draft had run.

## Related lessons

[arena free representation](../history/lessons/arena-free-representation.md), [effect ledger retirement](effect-ledger-retirement.md), [typed memory model](typed-memory-model.md).
