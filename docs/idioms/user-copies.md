# User copies with fault results

## Verifier-native form

A user address remains user memory (`MEM_USER` where the typed pointer kind
carries it), never an ordinary kernel object after a BTF cast. The stock
verifier rejects direct user BTF dereferences. Compile compatible reads to
`bpf_probe_read_user` for nonfaulting access, or `bpf_copy_from_user` in a
supported sleepable context. Destinations are verifier-sized stack/map/owned
memory; source size and bounds remain visible.

The [copy helper](../../kernel/kernel/bpf/helpers.c) returns zero or
`-EFAULT` and zeros the *entire destination* on partial failure. Linux
`copy_from_user` instead returns the uncopied-byte count and may retain a
copied prefix. These APIs are equivalent only if the source ignores that
prefix and uses a boolean success/failure result. LLVM must prove those
uses before conversion. A conversion based only on the callee name is not
sound. String helpers additionally differ in NUL, truncation and returned
length semantics; retain the exact source contract.

Copies needing Linux partial-copy semantics require a generic memory
operation exposing **bytes copied/uncopied and fault status**, plus the same
prefix/zero-fill semantics. Such an operation needs an existing stock
helper/kfunc memory-argument contract, bounded destinations and matching
sleepable/atomic context. There is no implemented universal mapping for it
in this design. Probe-write-user is not a general Linux `copy_to_user`
replacement: its context restrictions and nofault semantics differ.

## Compiler and L1

LLVM derives user address space, access width and destination bounds; keeps
success, partial-copy and fault CFG edges; and preserves error codes, zero
fill and allocation cleanup. It must not return substitute success or hide a
failed copy. For a fault-tolerant machine load, the original exception-table
fixup becomes an explicit result branch; the successful native memory
operation and fault output both need a verifier-valid representation.

L1 provides the appropriate sleepable/non-sleepable entry and generic effect
service only where kernel execution is necessary. It does not copy entire
kernel objects per call, bypass user access checks or treat arbitrary user
addresses as trusted. Allocation/ownership and blocking permission are
separate U contracts. The current non-sleepable FENTRY component entry cannot
use a sleeping copy helper merely because the original Linux function may
sleep; the entry must first support that source context.

## Soundness and limits

For each mapping, compare successful bytes, partial prefix, tail contents,
return values and fault behavior. Lifetime and access checks on the user
address remain those of the native primitive. Do not assume a user page will
remain mapped after checking it or between two independently faulting reads.
Copying a pointer from userspace never establishes a kernel-pointer type.
Fault paths must release the same acquired resources and preserve restart/
signal behavior.

Unbounded buffers, partial-prefix use, page-faulting access in a non-sleepable
entry, source-specific string semantics, user writes and missing destination
ownership remain unproven. Tests must include inaccessible pages and page
boundaries, not only a valid buffer.

## Real pilots

`memdup_user` and `strndup_user` combine user reads, allocation, faults and
cleanup. They are current-cohort targets, chosen to expose the full contract
rather than prove a standalone helper. A successful allocation-only or
native-call-only diagnostic is not proof that their compiled copies run.
Results: [pilot status](README.md).

**Pilot result: 0 built / 0 admitted / 0 running.** Both functions stop at
the nonstruct pointer-result entry contract. User-copy success and fault
behavior have not been exercised by their compiled bodies.
