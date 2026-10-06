# Tagged pointers

## Verifier-native form

Retain a tagged word as an integer for flag tests. When source analysis
proves a pointer-bearing encoding, compute the source untagged address and
use an untrusted readonly BTF cast for compatible record reads. Keep the
flag predicate and distinguish pointer, ID, immediate, null and sentinel
alternatives. BTF on an integer field does not itself prove that any bits
encode a pointer.

LLVM needs a storage/producer contract relating encoded bits, alignment,
mask and native pointee type, and a dominating predicate selecting the
pointer case. Carry that contract before inlining erases it. Preserve tag
updates and pointer-integer round trips exactly. A mask such as `~255` does
not independently prove either pointer provenance or a record type.

This form requires the encoded word to reach the verifier as a real scalar
from integer-typed native storage or an actual integer-result producer.
`ptrtoint` on a verifier pointer does not establish that kind: the
`next_uptodate_folio` pilot still fails on pointer `&=`. If native BTF describes
pointer-typed XArray storage, changing its compiler/debug type to integer is
not a solution. A genuine encoding-aware producer must expose integer bits
and preserve the source pointer/discriminator contract through standard APIs;
no general such producer is implemented here. An enclosing readonly cast
after the illegal bitwise operation cannot repair the preceding failure.

A KOperation can emit the corresponding native bit operation after its
stock proof sequence is checked. It cannot turn an arbitrary scalar into a
trusted kernel pointer merely by declaring a pointer-shaped result. A new
typed native producer is valid only if its actual runtime behavior/lifetime
meets the standard kfunc contract. A compiler declaration is not a runtime
producer or a stock-verifier special case.

## Compiler and L1

The compiler carries the encoding proof and separates integer flag tests
from record access. Existing LLVM MC lifting/KOperation emission supplies
instruction semantics. L1 supplies ordinary entry/epoch handling and actual
policy-free effect execution when needed. No per-subsystem decoding hook or
whole native function is substituted for the compiled body.

If the result must be writable, reference-acquired, per-CPU or RCU protected,
its source lifetime/authority contract must survive decoding through a stock
API that supports that kind. Readonly casts do not preserve those kinds.
Any generic service design must explain this transfer rather than relabel
its result.

## Soundness and limits

For each encoding, the pointer branch and alignment ensure the mask removes
only tag bits. The resulting numerical address denotes the same allocation;
source synchronization establishes lifetime. Null/sentinel/ID branches must
never reach the pointer cast. The integer tests and source guards are left
unchanged. A readonly view gives no write or ownership authority.

Multi-encoding words, pointer compression, address arithmetic changing
allocation, missing discriminator evidence, interior tagged pointers,
concurrent updates requiring an atomic snapshot and escaping protected
pointers are separate obligations. No general layout guess or trust-producing
cast is implemented.

## Real pilots

`next_uptodate_folio` and `shmem_get_folio_gfp` distinguish XArray
pointer entries from internal/value encodings before using a folio. They
also require reference, locking and iteration contracts. Both belong to the
current cohort. The encoding predicates and pointer branch must be proved
in their actual lowered bodies. A diagnostic whose tagged decoding remains
inside a native callee does not prove this mapping. Results and remaining
dependencies: [pilot status](README.md).

**Pilot result: 1 built / 0 admitted / 0 running.** The XArray pointer
bitwise operation is rejected; the second function lacks a matching native
BTF FUNC for publication. Both complete-function designs remain unproven.
