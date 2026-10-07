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

## Aligned producer subset and the remaining boundary

The configured-image leaves `folio_anon_vma` and `folio_mapping` supply a
smaller paired-reader experiment. Their original source closures have no
callees or imported storage. The exact BTF layouts are a 256-byte folio,
88-byte anonymous mapping and 152-byte file mapping. Both readers inspect
the mapping word's low two bits; the anonymous reader subtracts one on its
selected alternative. Neither is in the BusyBox trace. A fixture uses live
private source layouts, all four tags, NULL-base alternatives and both slab
predicate outcomes; pointer results compare fixture identity. This tests
actual encoded pointers, not only stand-alone integer discriminators.

The compiler-native form for a locally established aligned producer is:

1. If LLVM already proves that base `p` has alignment `A`, and scalar tag
   `t` lies in `[0,A-1]`, encode the actual pointer as byte offset `p+t`.
   Since those base bits are zero, `(uintptr_t)p | t` has exactly that
   address. Keep the original encoded word and its source field layout.
2. A low-bit mask `M=2^k-1`, with `M<A`, on `p+offset` equals
   `offset & M`. Compute the bits as scalar SSA while retaining the actual
   pointer capability. GEP offsets include their signed index extension,
   scale, constant offset and index-width arithmetic.
3. BPF instruction selection must retain pointer addition. The pilot C++
   pass materializes the scalar offset through a private direct-call BPF
   subprogram, then adds it to the actual pointer in the caller. The helper
   returns its scalar argument unchanged; the stock verifier follows the
   exact range through its entire body. It has no trusted implementation or
   native dependency. No pointer crosses this extra call. Source bytes,
   pointer kind and actual allocation bounds are unchanged. This is a
   compiler form, not an L1 decoder or runtime admission check.

`pointer_low_bits.cpp` implements this narrow local subset. It uses existing
LLVM alignment and known scalar bits, not record names or guessed BTF trust.
Unknown bases, unsupported masks and loads whose producer relation is lost
remain unchanged. The six negative compiler controls exercise that limit.
Host differential tests are compiler diagnostics, not closure admission.
The current [real-reader experiment](../../experiments/v-verifier/TYPE-CLOSURE-TAGS.md)
records the stock failures and the measured boundary.

A load of an encoded pointer across a source field or call boundary must
still retain the producer relation, tag SSA, nullable alternative and
lifetime. An alignment annotation on the containing folio cannot establish
those facts for `folio.mapping`. Generic recovery needs alias/reaching-store
analysis and a private-call contract or an equivalent verified owner
representation, preserving the real encoded word and atomic snapshots.
Changing a callee's BTF type or introducing an arbitrary cast is unsound.
The local producer form does not prove shared tagged storage, publication,
reference acquisition, reclamation or generally decoded pointer exports.
