# U, V, P and RT

U/P: a generic late LLVM transform can trade divisor-word spills for fixed-width
word extraction. `rematerialize.h` recognizes an i64 full word with same-block
`high = lshr whole,32` and `low = and whole,0xffffffff`, high used as a UDiv
divisor, a later full-word multiply, and consumers of both words in other blocks.
It uses no Linux/helper names. One pair/eight cross-block operand uses match in
the retained scheduler body and in the full-result arithmetic fixture.

Exact shape: leave each original extraction and same-block use in place. For
each cross-block operand use, clone that extraction immediately before its
consumer and replace only that operand. For a PHI, put it before the incoming
predecessor's terminator. Require the full word to be available at insertion;
refuse an EH-pad insertion. Preserve extraction flags/metadata and attribute
the copy to the consumer's source location. No cleanup pass follows the rewrite;
a general CSE pass can restore the old long live ranges.

This recomputes deterministic scalar bits from the same value; no call, load,
store, assumption, branch or check is introduced or removed. The division
fixture already uses the existing frozen source operands. Defined inputs keep
their exact values; no new source memory read or speculative division occurs.

Machine evidence: the two word slots disappear, while the normalized upper
dividend still needs one slot. The frame shrinks80→64B and RBP-based accesses
25→16. Fixed-register DIV pushes/pops each increase by one; total static code
grows by four instructions/six bytes. The two-divide route's syntactic upper
bound grows277→281. Do not infer latency from these counts or make this an
unconditional speed optimization. A backend decision based on register pressure
and extraction cost is the appropriate integration point.

V: all26 protected-read instructions, six NULL-check instructions, six source
loads, four stores and two source native calls remain. Eight other negative
matcher controls and three positive controls, including PHI edges, verify.
The old64-round fallback and both quotient corrections remain intact. No
verifier, bytecode, JIT, budget, global-storage or native instruction contract
changes are involved.

RT: the same observer-free135-binding recipe can carry this object; there is
no new entry mechanism, lookup, lock or argument adapter. Calls into native
lock/unlock remain source operations. This prototype does not grow the active
set or solve the full827-object storage refusals. Newer typed-global/BPFv4 image
replay, upstream256-cap admission and the few-nanosecond target remain open.
