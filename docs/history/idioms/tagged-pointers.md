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

A read-only pointer field used only as a boxed integer can use the ordinary
checked integer reader in `btf_type_pass.cpp`. `numeric_address_uses.h` follows
every use after the source's explicit integer cast; pointer reconstruction,
stores, unknown calls and assembly exclude this case. On the supported 64-bit
BPF target, the reader loads exactly the same word with the source alignment
and volatility, so the original casts and arithmetic retain their results.
Its stock untrusted-memory argument grants no pointee authority; source types
remain available for linking. This handles numeric payloads, not decoding a
tagged word for later dereference.

The numeric-use analysis also recognizes `llvm.bpf.compare`, which BPF
optimization uses for integer comparisons. Preserve the predicate, operands
and branch; its Boolean result follows the same complete use check as an
ordinary integer comparison. It adds no pointer, write or non-null authority.

Closed read graphs also follow full-width integer storage, source offsets,
AND/OR/XOR address encodings and address selections. Keep the encoded bytes,
masks,
NULL/sentinel discriminators and casts; outline each reached load through the
ordinary untrusted-memory reader. A `select` condition controls an address
choice without carrying its bits into the address; its value operands still
receive the complete use check. Reads retain width, alignment and volatility.
Every 64-bit bitwise operation retains its original operands and result,
including dynamic masks, high-bit restoration and XOR keys. Outlining the
original word load returns scalar bits; the independently verified reader
checks each decoded-address load. The bit operations establish no allocation,
alignment, pointer capability, reference or write permission. Non-word address
intermediates, encoded-word escapes, writes, atomics and unknown calls remain
outside this rule. General protected-pointer decoding still needs its
source lifetime and publication contract.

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

Allocation identity follows the source encoding contract when that contract
proves a mask removes only tag bits; integer masking alone establishes none.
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
[Status](../../../experiments/v-verifier/STATUS.md).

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
  every projection uses a proper low-bit mask on the same ordinary
  nonvolatile, nonatomic load. Nested masks share the largest projection,
  with each smaller source mask applied to that scalar in the callee.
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

The [reader closure test](../../../experiments/v-verifier/TYPE-CLOSURE-TAGS.md)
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

These passes remain opt-in pilots. An alignment annotation on the containing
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

The [tree experiment](../../../experiments/v-verifier/TYPE-CLOSURE-TREES.md)
reaches the original first-node traversal after preserving its fixture's
integer-stored encoding. It gains no admission: a stack-pointer result
cannot cross that private call. The successor retains its original
parent/color mask; local encoding alone does not recover a loaded parent's
capability or its tag relation across calls. Its source decoder remains an
open obligation. These are two failed closure pilots, not a tagged-pointer
rollout or a universal decoder. The host encoding regression compares
63 inputs / 882 scalar observations, with zero differences and eight
unsupported controls; host equality is not a closure proof.

## Multiple discriminators and known private argument equality

If one source word is tested with masks `M1` and `M2`, both proper low-bit
masks, their union `M` is the larger mask. Carry `(word & M)` only after
the existing reaching-store and private-owner obligations succeed. Then
`(word & M) & Mi == word & Mi` for every supported source test. Preserve
the actual encoded field, all original branches, and the pointee capability.
Different loaded words, volatile/atomic observations, alias uncertainty
and differing source stores remain excluded. A largest scalar projection
does not decode an arbitrary pointer or establish ownership.

The opt-in `ebpfos-private-argument-equalities` pass preserves a second
ordinary fact: all direct callers of a private function pass the exact same
SSA pointer value in two parameter positions. Its reduced private ABI sends
that value once, maps both logical source parameters to it, and preserves
the source body. Source pointer differences can then simplify through normal
LLVM optimization; no pointer arithmetic is masked or hidden from admission.
Public/address-taken entries, conflicting callers, self-recursive calls, musttail,
operand bundles, copied/special ABI slots, differing parameter attributes,
noalias parameters and inconsistent debug prototypes are excluded. It requires
no runtime check or L1 service. Copying attributes cannot turn distinct by-value
objects into aliases; merging differing read/write promises would change what
the optimizer may assume. Both remain separate formals.

The LLVM parameter list, caller attributes and debug/BTF prototype are
changed together. A surviving formal keeps its actual source type and new
slot number; the removed source formal becomes a local debug alias. This
prevents its stale argument number from colliding with a later tag parameter.
The original named source function remains a direct BPF body. The relation
holds only for those closed callers; it says nothing about another caller
passing a different pointer or an interior page.

## A decoded view from a complete bounded private producer

For the narrower producer `word = address(p) + t`, with actual global or
stack base `p`, proven alignment greater than `M`, and complete byte offset
`0 <= t <= M`, the low-bit projection is exactly `t`. A source decoder
`select(word & M == c, inttoptr(word - c), NULL)` therefore selects exactly
`p` on its true alternative. The compiler can pass the actual base capability
beside the scalar tag and use it in that alternative. It retains the source
condition, NULL alternative, other field-word uses and all stored bytes.
This is a proved pointer relation, not a cast from an unknown integer.

The C++ pilot requires every closed caller to prove that complete bounded
GEP producer, and uses the same largest source mask in the equality test.
The private byte-base parameter has its real pointer prototype in BTF;
it preserves the caller's stock capability and creates no new pointer kind.
The source decoder has no new validation, offset clamp, lookup or trusted
implementation. Apply this recovery before outlining tag offsets so that
the actual complete producer expression is still available.

Higher offsets are deliberately excluded: `(p + 16 + t) & M == t` does not
make `(p + 16 + t) - t` equal `p`. The host control reads a different byte
at that higher offset and compares the complete source result. Select/PHI
producers, unknown bases, nonintegral pointers, unbounded offsets, missing
alignment, and source conditions testing only a smaller mask cannot obtain
the extra base parameter. Scalar-only tag recovery may still be valid there.
This local representation supplies no shared publication, RCU/reference
protection, reclamation or independent public decoding contract.

The [head-page closure](../../../experiments/v-verifier/TYPE-CLOSURE-PAGE-ADDRESS.md)
retains the complete original `page_address_in_vma` body and admits/runs
it in this producer context: **2,048 paired returns and forty-word states,
zero differences**, including 36 successful address calculations. The exact
object passes canonical stock admission and source/BTF/body/execution joining.
Earlier mask and negative-offset rejection controls are retained. This adds
one configured-image function outside the BusyBox trace. File-backed success,
tail pages, independent public decoding and concurrent MM lifetime remain open.

## Decoded bases in closed private word slots

The [private parent-word pilot](../../../experiments/v-verifier/TYPE-CLOSURE-PRIVATE-PARENTS.md)
carries the actual base through local encoded storage. For `M = 2^k - 1`,
an actual whole private allocation `p` aligned above `M`, and a complete
tag `0 <= t <= M`, both `address(p) | t` and `address(p) + t` satisfy
`word & ~M == address(p)`. A pure tag with no upper bits decodes to NULL.
An arbitrary scalar or an alignment annotation on an unknown integer cannot
establish the base.

The opt-in C++ `ebpfos-private-encoded-slots` pass enumerates finite
constant-offset private cells, including source PHI/select address choices.
Every potential cell must have a known eight-byte producer dominating the
read. Every overlapping writer must be an exact, nonvolatile, nonatomic
eight-byte store with the proved expression. No unknown call is crossed,
even if annotated read-only. Possible private-address bytes are followed
through SSA and private stores/loads; storing them outside the private graph
or returning them excludes the rule. Relational comparisons can remain
scalar observations.

LLVM's Boolean `bpf.passthrough` condition marker is a supported pure
intrinsic when its value contains no private-address bytes. It stays in the
IR; it creates no pointer capability. Pointer-valued and address-carrying
forms remain excluded. Recognizing this target-generated condition must not
turn the unknown-call exclusion into a generic read-only-call allowance.

LLVM also classifies volatile reads as possible memory effects. An exact
eight-byte, nonatomic volatile read from a proved unescaped ordinary private
cell observes its bytes without writing them. Such an observation can coexist
with the producer proof, with the read, volatility and ordering unchanged.
This does not permit a volatile decoder: the transformed masked load must
still be nonvolatile. Public/MMIO, atomic and unresolved observations remain
excluded. Private RAM provenance is the reason this read cannot supply an
unknown writer; volatility alone is insufficient.

Each original store remains at its original address with its complete word.
The compiler carries its decoded base in a private temporary pointer slot,
updated on the same source paths. A source-selected address selects the
corresponding temporary slot. The masked result becomes the pointer's integer
projection, so the existing source NULL tests and uses retain their value.
This is executable LLVM lowering: the original mask operation is replaced,
not merely decorated with a type. The source before/after IR and proof
obligations are retained. There is no trusted decoder, added validation branch
or change to the source object's fields, layout or public ABI.

By induction over source stores, the carrier equals the decoded stored word
on every supported path. Dominating initialization establishes the base case;
complete writer and escape analysis preserves it. Pointer authority comes
from the actual source allocation, and the stock verifier checks every
temporary store/load, access, branch and traversal backedge. Compiler
temporaries are not component data or an additional live type version.

The complete original `rb_next_postorder` algorithm now admits and runs inside
its owning fixture: **256 paired inputs and forty-word states, zero
differences** in separate four-vCPU KVM guests; exact-object canonical
admission also passes. Its four cells have eight source producers, including
NULL-parent initialization. The original source word bytes remain intact.
The source root is ordinarily inlined, so the unchanged coverage checker
excludes it from headline function counts.

This proves private acyclic-node inputs, not general shared red-black trees.
Volatile/atomic encoded accesses, partial writes, overlapping memory fills,
unknown writers, escaped graphs, missing dominating initialization, dynamic
addresses, cyclic address PHIs, public/unknown bases and cross-call decoded
returns remain excluded. Closure construction supplies lifetime; this creates
neither `MEM_RCU` nor a reference, allocator, ownership or reclamation protocol.

When an excess pointer argument is used only by explicit integral `ptrtoint`
operations, its compiled argument can be its 64-bit address value. Caller
conversion followed by the original conversion or truncation gives the same
bits on every defined source call. Preparation retains this requirement across
extraction; bodies are rechecked and the original source prototype still governs
component linking. Pointer memory uses, forwarding, special ABI slots and tagged
types are excluded. The integer supplies no pointer authority; the stock verifier
still checks every consumer and the existing scalar argument array.

A wholly unused pointer input, at any arity, instead becomes a constant zero word.
The compiler checks every executable use, retains the source prototype across
extraction and linking, and preserves evaluation of caller operands. No address
bits or pointer capability enter the scalar array. An unused `nonnull` promise
can be dropped. BTF type tags remain in the logical source signature and source
locals while the physical scalar needs no pointee size. No tagged address is
resolved or accessed. Parameter declaration contracts, special ABI slots,
escaped callable interfaces and unrecognized annotation kinds remain excluded.
The available body is rechecked even when preparation marked its input unused.
The [unused-argument record](../../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md)
contains focused stock checks and separate native/eBPF effect comparisons;
WK alone measures the whole-image admission change.

An explicit numeric address argument can also be observed in a complete
integer field of a declared record or nested fixed array. The argument
classifier resolves permitted source aliases and checks the exact field,
width and constant displacement; padding, pointer fields, unions, bitfields,
const/annotated storage, atomic stores and reconstructed addresses are excluded.
Only its existing scalar-tail transport changes. Every original store and
writer contract remains; pointer-read analysis is unchanged. The
[integer-field control/CSV](../../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md)
records one scoped Linux admission and the separate KVM comparison; WK credit
awaits a containing run.
