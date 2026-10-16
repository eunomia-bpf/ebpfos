# Arithmetic argument

Let B=2^32. Inputs are high*2^64+low with divisor!=0 and high<divisor, so the
quotient fits one64-bit word. All machine calculations use unsigned words.

For a zero high half, ordinary64-bit division suffices. For divisor<B, divide
(high*B+upper(low)) and then(remainder*B+lower(low)). Each partial dividend
fits64 bits because its high digit is less than divisor. Each quotient digit
is less than B. This also handles variable small divisors.

Otherwise shift divisor left by s∈[0,31] until its top bit is set, shifting
the full dividend by the same amount. The normalized high word stays below
the normalized divisor: at worst(high+1)*2^s−1<divisor*2^s. The implementation
avoids a shift by64 when s=0. Write normalized divisor v=v1*B+v0, v1>=B/2.

For either quotient digit, take N=u*B+a where u<v, a<B. Estimate
qhat=floor(u/v1), rhat=u−qhat*v1. The true digit q=floor(N/v) is below B.
It cannot exceed qhat. Also N<(q+1)*v implies
u<(q+1)*v1+(q+1)*v0/B<(q+1)*v1+B. Therefore
(qhat−q−1)*v1<B; since v1>=B/2, qhat−q<=2.

An estimate is too high exactly when qhat>=B or
qhat*v0>rhat*B+a. Check qhat>=B first, so an oversized estimate never causes
an overflowing product comparison. Otherwise both comparison sides fit64
bits. A correction subtracts one from qhat and adds v1 to rhat. If rhat
reaches B, the corrected estimate is no longer too large, and no second
comparison is needed. Otherwise perform the same comparison once more.
At most two corrections suffice by the bound above. They are conditional
straight-line code, not a run-time iteration budget.

Compute u*B+a−qhat*v modulo2^64. Its mathematical value is the remainder,
between0 and v−1, so the unsigned wrap deliberately cancels equal high
digits and preserves the exact remainder. Repeat for the second quotient
digit. Join the two digits and shift the normalized remainder right by s.
No128-bit operation, reciprocal estimate, native call or new opcode is used.

The LLVM guard and repeated uses share frozen inputs. The source loop,
including its old behavior outside the nonfaulting domain, remains verbatim.
Its memory/native effects are outside the arithmetic region and stay ordered.
A separate native fault-path argument is still required before treating the
old DIV lift as equivalent on faulting inputs.

The small-word model checks the same digit construction at B=4,8,16,
including oversized estimates and carry stops. It explicitly demonstrates
that deleting the second correction is wrong. These finite cases and the
KVM/host differentials are checks of the implementation, not the proof of
the general bound above.
