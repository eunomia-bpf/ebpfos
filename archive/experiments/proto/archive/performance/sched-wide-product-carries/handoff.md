# U, V, P and RT: exact shape

P/U: in `plan/asm_lifter.h::liftWideMultiply`, after decoding the actual unsigned
64-bit MUL and establishing its two outputs, replace the expanded pair with:

```
a0=a & 0xffffffff; a1=a>>32
b0=b & 0xffffffff; b1=b>>32
t=a1*b0 + ((a0*b0)>>32)
w=(t & 0xffffffff) + a0*b1
high=a1*b1 + (t>>32) + (w>>32)
low=a*b
```

Use ordinary wrapping64-bit arithmetic and one stable value for each repeated
operand. Both carry additions fit64 bits by the argument in `arithmetic.md`.
Return the same physical low/high outputs, preserving source constraints and
all surrounding effects. No new KOperation, native helper or verifier rule.
`product.h::emit` implements this. Its generic complete-graph recognizer is a
late prototype bridge for retained IR, not a function-name product exception.
Emit before the earlier output if using that bridge. Existing flags may
restrict old inputs; never copy them onto a different arithmetic expression.
Keep extra live users, source loads/stores, checks, barriers and calls.

The existing LLVM i128 producer already computes its low word directly. If
sharing its unsigned high-word helper, preserve the small-u32 guard, actual
upper-source-word cross terms and signed corrections; the two-output unsigned
identity alone cannot justify deleting them. The earlier eligibility prototype
covers that separate signed comparison shape.

The real source body loses12 instructions. Product-only614→579B; composed with
the previous digit divider1343→1309B. Spill slots stay7/10, composed stack
operands27→28. Do not claim register-pressure or nanosecond savings. The earlier
inlined divider remains prototype-only, including its old fallback outside
`d!=0 && high<d`; this product rule changes none of its fault obligations.

V/U: the same three protected reads account for26 emitted instructions, and
two NULL checks account for six. They remain intact. Remove them only after
actual typed source inputs/lifetimes establish the required facts. This retained
cohort predates newer typed-global lowering; there is no private-map conversion
or authority repair here. Port to the current source pipeline before WK claims
any admission delta or closure gain.

RT: use the composed object recipe in `reproduce.md` if this arithmetic is
wanted in the existing switch fixture. The same135 bindings publish together
with one existing journal and540 matching prefix records, no hit observers,
no errors, then restore native. This is not the whole827 set and not a new
execution count. The direct source call has the existing ENDBR+JMP prefix;
there is no per-call activation lookup/lock/argument adapter to delete here.
Native lock/unlock calls are source operations, not dispatcher overhead.

All workstreams: the borrowed image's historical2048 cap prevents claiming an
upstream256-limit replay. No limits/checks were changed. The few-nanosecond
performance goal remains open. See the instruction ledger rather than adding
historical timing deltas across different objects or instruction sets.
