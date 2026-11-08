# Allocation, free and ownership transfer

Status: end-state draft; no complete closure proof. Allocators, slot
operations and destructors are compiled eBPF closures, as required by the
[design](../../../docs/design.md).

## Verifier-native representation

A successful allocation needs a stock-recognized owned, typed object;
failure retains source NULL/error behavior. Existing `KF_ACQUIRE`,
`KF_RET_NULL` and `KF_RELEASE` contracts describe reference obligations,
but attaching flags to a declaration cannot implement a compiled producer.
That producer's supported representation remains a design obligation.
A trusted borrow is not a consumable reference.

Ownership transfer is explicit:

```
owned object -> consuming publication -> owned slot
owned slot   -> synchronized take     -> owned object
owned object -> consuming free        -> no live object
```

A raw pointer store is not a transfer. The destination must retain exactly
one owner with source-equal layout and destruction rules. Map kptrs cannot
replace source slots if that changes the shared representation.

## Compiler and runtime

C++ analysis derives allocation, initialization, cleanup, publication,
taking and destruction from the IR and contracts. Preserve cache, flags,
size, alignment, zeroing, charging and errors. A writer census alone proves
neither ownership nor exclusive lifetime.

A consuming operation consumes on every outcome. Conditional insertion
must either have proved infallible preconditions or return the rejected
object as a fresh owned reference with explicit status. A sometimes-consuming
bool result cannot be marked unconditionally releasing. Replacement returns
or destroys the old owner; take synchronizes removal rather than relabelling
a borrowed load. Preserve RCU grace periods.

The compiled owner/runtime implements allocation and slot state. Hardware
memory/atomic instructions use KOperations only where necessary. The entire
allocator, release and destructor closure remains compiled; no external
machine-code allocator service is proposed.

## Soundness and limits

Success creates precisely one resource and ownership obligation; failure
creates neither. Every exit frees, transfers or returns every owned resource.
Transfer invalidates aliases and establishes one destination owner. Taking
removes that owner under source synchronization. Preserve publication and
reclamation order and do not introduce hidden fallible reservations.

General stock representations for arbitrary Linux allocation/slots,
conditional consumption, ambiguous destruction, RCU transfer and escaping
returns remain unproven.

## Closure pilots

`anon_pipe_put_page`, `anon_pipe_buf_release` and `fd_install` are candidates.
Link producers and owning caller protocols. The pipe buffer leaves a stale
`page` field whose validity is in its caller; clearing it changes behavior.
`fd_install` has a warning branch without publication and cannot be labelled
unconditionally consuming without proving its precondition.

Construct objects through closure exports; exercise allocation failure,
transfer, take and free in four-vCPU KVM. Compare outputs and state with the
native oracle run separately. Reject double consumption, missing cleanup
and stale aliases. Allocation/free-only tests do not prove slot transfer.
No complete closure admission/execution is claimed.
The [private FIFO pilot](../../archive/experiments/u-imports/KFIFO-SOURCE-CLOSURES.md)
constructs a borrowed-buffer descriptor through the original source export and
runs its original consumers. It has no heap producer, release or transfer;
its four admitted bodies add no allocation/ownership coverage.
Historical evidence: [history](../2026-10-06-effect-idiom-transitional-notes.md).
