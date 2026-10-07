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
Two private aligned-producer reader closures have passed; shared publication
and general decoding authority remain open.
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

`pointer_low_bits.cpp` implements this local subset. The optional
`ebpfos-private-tag-facts` pass adds a scalar low-bit argument to private
read-only leaves when all of these obligations hold:

- The exact loaded pointer field is a constant offset from a source argument;
  all masks use the same proper low-bit mask and ordinary nonvolatile,
  nonatomic load.
- Every direct caller supplies an uncaptured stack object. Every predecessor
  path reaches the same definite pointer store without a possible intervening
  overlapping write. Alias uncertainty, divergent stores and cycles reject
  recovery.
- The stored value has a scalar tag expression from an actually aligned
  producer, an integral encoded word, or select/acyclic-PHI alternatives
  whose tag expressions are all known. GEP index width, signed extension
  and scaling are preserved.
- The callee cannot mutate the field or call unknown code. Public entries,
  address-taken functions, unknown callers, musttail calls, operand bundles
  and functions already using all five BPF argument registers are excluded.

For this subset, the loaded word equals the proven reaching store; hence
its masked bits equal the extra scalar argument at every supported call.
The source field's encoded bytes and actual pointer remain unchanged. Only
its scalar discriminator projection uses the extra argument. The callee's
original pointer return types, parameters and private visibility remain in
BTF; the additional argument has its real unsigned 64-bit type. Whole
caller/callee admission follows every compiled body. No L1 operation or
runtime validation grants pointer trust.

The [reader closure test](../../experiments/v-verifier/TYPE-CLOSURE-TAGS.md)
executes `folio_anon_vma` and `folio_mapping`: **2 admitted / 2 running,
64 paired cases, zero differences** in separate four-vCPU KVM guests. Their
source masks are recovered across the actual field and direct call; the
file reader also requires following the reaching store across slab-test
branches. The exact object passes fresh canonical-image stock admission. M2
joined these readers after replaying the archived C++ extractor against pinned
IR and raw BTF: source bodies, graph and declarations match byte for byte.
This verifies the selected closure without re-pinning the changed ELF. These
configured-image leaves are outside the BusyBox trace. Compiler diagnostics
add 254 host cases / 762 scalar results and twelve unsupported controls;
they are separate from the real KVM proof.

Both passes remain opt-in pilots. An alignment annotation on the containing
folio cannot prove the pointee's alignment or lifetime. This proof covers
private nonescaping storage and complete known callers. It does not cover
shared tagged words, concurrent or atomic publication, reference acquisition,
reclamation, unknown loaded producers or standalone public decoded-pointer
exports. Recovering a scalar tag is not recovering pointer authority.

## Integer-stored encodings and tree decoding

The local encoding pilot also handles `ptrtoint(p) | t` and
`ptrtoint(p) + t` whose result remains an integer, as in an rb-node's
parent/color word. On integral 64-bit address-space-zero pointers with
64-bit indices, LLVM must already prove base alignment `A` and every tag
bit outside `[0,A-1]` zero. The replacement is the integer projection of
non-inbounds byte GEP `p+t`, followed by the existing verified scalar-index
form. For OR, the aligned low bits make OR and addition identical; ADD is
already that address arithmetic. The original integer field, full word,
volatile store and source ordering remain intact. No new dereference or
pointer authority is granted. Unknown alignment, wider tags and other
address spaces remain unchanged.

The [tree experiment](../../experiments/v-verifier/TYPE-CLOSURE-TREES.md)
reaches the original first-node traversal after preserving its fixture's
integer-stored encoding. It gains no admission: a stack-pointer result
cannot cross that private call. The successor retains its original
parent/color mask; local encoding alone does not recover a loaded parent's
capability or its tag relation across calls. Its source decoder remains an
open obligation. These are two failed closure pilots, not a tagged-pointer
rollout or a universal decoder. The host encoding regression compares
63 inputs / 882 scalar observations, with zero differences and eight
unsupported controls; host equality is not a closure proof.
