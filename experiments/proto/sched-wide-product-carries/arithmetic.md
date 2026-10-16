# Complete unsigned product

Let B=2^32, a=a1*B+a0 and b=b1*B+b0, with all four digits in[0,B−1].
Write p=a0*b0, t=a1*b0+floor(p/B), and w=(t mod B)+a0*b1.
Both additions fit one64-bit word:

- t ≤(B−1)^2+(B−2)=B²−B−1.
- w ≤(B−1)+(B−1)^2=B²−B.

Expansion gives
`a*b = a1*b1*B² + (a1*b0+a0*b1)*B + p`.
Collecting the carries gives
`high = a1*b1+floor(t/B)+floor(w/B)` and
`low = a*b mod B²`. The high word also fits64 bits because the complete
unsigned product is smaller than B⁴. The emitted operations are ordinary
wrapping word operations, with no transferred overflow or disjoint flags.

The matcher checks the complete old low expression AND the complete old high
expression: four partial products from the same masked/shifted operands,
exact32-bit splits, the three-term middle sum and all four high terms.
Commuted products and reassociated adds are allowed; wrong constants, missing
carry terms and mismatched partial products refuse. Existing flags restrict
source definedness; the identity holds for every defined input. Freezing the
two scalar inputs once gives coherent repeated uses, including undef. No
memory operation, call, barrier, access check or source error path is removed.
Additional users of partial products keep those computations alive.

Both output roots share a block. Emit before the earlier root, since Clang may
emit either word first. Original arithmetic operands dominate both roots.
InstCombine and dead-code removal run only on functions with a recognized
complete product. This is unsigned64×64→128; do not discard upper source-word
cross terms or signed corrections when adapting an LLVM i128 multiplication.
