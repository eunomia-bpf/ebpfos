# Why32 bits suffice for normalization

The unchanged divider first handles high==0 and divisor<2^32. On the remaining
path, divisor>=2^32. Write divisor=u*2^32+l, with u a nonzero32-bit word.
Then `clz64(divisor)=clz32(u)`, between0 and31. Lower bits cannot affect the
position of the highest set bit because u!=0.

The new code computes that count using unsigned32-bit steps16,8,4,2,1. A step
shifts only when the current word is smaller than2^(32−bits), so it discards
no set bit. The sum of step sizes is exactly the leading-zero count. The final
one-bit step need only update the count. The complete normalized divisor is
then `divisor << count`, computed once with a count below32.

The full dividend uses the unchanged normalization expression: high shifts by
that count, low supplies its top bits only when count!=0, and low shifts by the
same count. The unselected carry expression still masks its shift count so
there is no shift by64. Quotient estimates, both possible corrections for each
digit and wrapping remainder reconstruction are unchanged. The existing
nonfaulting guard `divisor!=0 && high<divisor` and original64-round fallback
are unchanged. Native fault behavior outside that domain remains a separate
obligation; the fallback is not a proof of that behavior.

This is pure unsigned scalar arithmetic. No source access check, memory effect,
call, loop progress test or instruction contract is removed. The normalization
identity is general; the finite host/KVM comparisons check its implementation.
