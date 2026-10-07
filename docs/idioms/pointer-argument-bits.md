# Address bits across private compiled calls

The original `memset_orig` assembly body tests `RDI & 7` to align its stores.
Its lifted IR consequently applies integer AND to a pointer. The stock verifier
rejects that operation. Merely representing subsequent additions as GEPs
does not establish a scalar meaning for this predicate.

`ebpfos-pointer-argument-bits` specializes a private compiled function's
signature with an additional scalar argument for an exact address projection.
It handles proper low-bit masks of a full-width pointer argument. All uses of
the function must be direct, available calls; every caller must supply a proved
projection. Public signatures, address escapes, recursive calls, operand
bundles, mandatory tail calls and signatures already using five argument
registers are excluded. Nested masks on one argument use the largest mask,
then retain each original mask in the callee. It has no function-name cases.

Truncating a full-width address to `k < 64` bits is also its exact low-bit
projection, with mask `2^k - 1`. The caller must prove this larger projection;
for example, a byte projection from a GEP requires a base aligned to at least
256 bytes. A 32-bit projection is not proved by that alignment. The original
truncated width and every subsequent arithmetic/flag computation are retained.
Repeated invocations can project a second pointer argument, subject to the
same complete caller proof and the five-register argument limit. This lets
decoded comparisons of two byte registers use scalar inputs while both full
pointer arguments still serve their original memory operations.

The proof and expression emitter are the existing `tagExpression` and
`emitTagExpression` in `private_tag_facts.h`. For a known aligned base `p`,
alignment greater than mask `M` proves `address(p) & M == 0`. For a GEP from
such a base, its scalar byte offset `t` proves
`address(p + t) & M == t & M`, with pointer-width modular arithmetic. Selects
and acyclic PHIs retain their original choice; an existing integral `inttoptr`
has exactly its existing integer's low bits. Unknown pointer origins fail
the proof. Integer projections grant no pointer authority.

Each rewritten direct call supplies the exact original projection computed
from these expressions. The compiled callee retains its pointer argument
for memory operations and uses the scalar only for its original predicate.
Loads, stores, ordering and conditions therefore remain the same. The extra
argument and both compiled bodies are ordinary verifier-visible code, with
updated debug signatures. No alignment is asserted, no memory capability is
manufactured, and no runtime test or native binding is introduced. This rule
combines with [pointer register state](pointer-register-state.md) to preserve
pointer capabilities through the ensuing machine-register loops.

Host tests compare 1,024 write sequences with distinct real aligned allocations
and multiple callers/masks. They also check that one unknown caller blocks
specialization, and that public, escaped and full-register signatures stay
unchanged. The assembly lane records real KVM outcomes separately.
Another 1,024 comparisons exercise two byte-address projections, all 256 low
byte values, signed byte differences and both memory loads. Insufficient
alignment for a wider projection remains excluded.
