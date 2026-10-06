# Tagged pointers

## Verifier-native form

Encoded words remain real integers for flag tests. A source producer/storage
contract relates bits, alignment, mask, alternatives and pointee type.
A dominating discriminator selects the pointer case. NULL, ID, immediate
and sentinel alternatives never reach pointer dereferences. Masks alone
establish neither allocation nor authority.

An untrusted BTF read view may describe a proven decoded record, but cannot
supply missing lifetime, write, reference, RCU or per-CPU kinds. Where
semantically possible, retain a pointer capability alongside scalar tags.
Raw encoded storage needs an equivalent verifier-native representation
throughout its owner/callers, preserving observable bytes and atomicity;
changing its debug type is insufficient.

`ptrtoint` does not permit arbitrary bitwise operations on a verifier
pointer. A later cast cannot repair an illegal mask. KOperations prove
individual machine bit instructions, not arbitrary scalar-to-object
conversion. No universal tagged-storage producer is implemented here.

## Compiler and runtime responsibilities

C++ passes retain actual producers, encodings, storage types, discriminator
edges and round trips before optimization erases them. LLVM MC/KOperations
preserve instruction semantics without hiding structure or adding admission
through runtime validation.

The owner implements encoding, publication, decoding and lifetime exports
as compiled code. The runtime supplies typed linking, layout epochs and
context. It supplies no subsystem decoder or arbitrary pointer authority.
Updates preserve atomic snapshots and ordering. Escape requires U's genuine
ownership/reference contract.

## Soundness and limits

Alignment and masks remove only tag bits, yielding the same live allocation.
Other alternatives retain their source interpretation. Reads and updates
preserve whole storage words, ordering and synchronization. Splitting tags
must not replace one atomic update with two observable stores.

Multiple encodings, compression, interior pointers, unknown discriminants,
unproved lifetime, concurrent mutation and protected-pointer escape remain
unresolved. A read view is not general decoding authority.

## Closure pilots

`next_uptodate_folio` and `shmem_get_folio_gfp` include XArray encodings,
references, locks and iteration. Prefer smaller real closures if these
obligations are not covered; do not cut dependencies. Construct pointer,
ID, value and sentinel cases through actual exports; compare outcomes and
state with a separate native oracle. Keep actual source discriminators.
No complete tagged closure has passed.
[Status](../../experiments/v-verifier/STATUS.md).
