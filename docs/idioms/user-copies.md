# User copies with fault results

## Verifier-native form

User addresses retain their user-memory kind (`MEM_USER` where supported),
never ordinary kernel-object authority after a cast. Destinations have
verifier-visible extents and write ownership. Stock `bpf_probe_read_user`
and sleepable `bpf_copy_from_user` provide bounded contracts whose semantics
must match the source before conversion.

These helpers return success or `-EFAULT` and zero the entire destination
on partial failure. Linux `copy_from_user` returns an uncopied-byte count
and can retain a copied prefix. Conversion requires proving that the source
ignores that prefix and only observes success/failure. A name match is
insufficient. Strings additionally differ in NUL, truncation and length.

General partial copies require bytes-copied/uncopied and fault results with
source-equal prefix and zero fill. The copy loop is compiled code; each
faulting machine access uses its single-instruction KOperation/proof
contract and exception-table fixup. There is no external machine-code copy
service. Destination size and sleepable/atomic context remain visible to
the stock verifier. Nofault writes do not establish general copy-to-user
semantics.

## Compiler and runtime responsibilities

C++ passes preserve address spaces, widths, bounds, success/partial/fault
CFG edges, errors, zero fill and cleanup. LLVM MC interprets exception-table
sections structurally. Fault results cannot become substitute success.

The compiled runtime supplies context and genuine sleeping rules.
Allocation/cleanup are compiled owner exports under U's ownership contract.
Fault delivery uses KOperations and compiled exception handling. No
whole-object copy is introduced for component calls; user pointer bytes
never manufacture kernel-pointer authority.

## Soundness and limits

Compare bytes, prefix, tail, returns and resource state on success and
faults. Preserve access checks and restart/signal behavior. Mapping checks
cannot ensure pages stay mapped; independent loads can fault independently.
Atomic and sleeping copies cannot exchange their contexts.

Unbounded buffers, partial-prefix use, missing fault contracts, strings,
user writes and destination ownership remain unproven. No universal copy
lowering is implemented by this design.

## Closure pilots

`memdup_user` and `strndup_user` need complete allocation/copy/free closures.
Test valid buffers, NUL boundaries, inaccessible pages and cross-page faults.
The eBPF driver obtains owned destinations through closure exports; the
separate native oracle uses the same input bytes and page protections.
A helper-only test proves neither function. Neither complete closure has
passed. [Status](../../experiments/v-verifier/STATUS.md).
