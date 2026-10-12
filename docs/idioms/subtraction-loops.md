# Pure subtraction with counters of different widths

The generic C++ rule in [subtraction_loops.h](../../tools/componentizer/idioms/subtraction_loops.h)
summarizes a pure unsigned repeated-subtraction loop. Its entry edge proves
`N >= D`; its only iteration results are `remaining -= D` and constant-step
integer accumulators, and only final updated values escape. Memory operations,
calls, volatile/atomic effects, variable steps and escaping intermediate values
exclude the summary. This is an arithmetic rule, independent of function names.

For positive D, the iteration count is the full remainder-width `Q = N / D`
and the final remainder is `N % D`. An accumulator of width W becomes
`start + convert_W(Q) * step`, using its original modular arithmetic. Conversion
happens before accumulator multiplication/addition. In particular, a 32-bit
quotient counter may wrap while the 64-bit remainder still uses the complete
quotient. Entry bypasses and final source stores remain in their original places.

A real value or branch-edge proof of nonzero permits the arithmetic directly.
Otherwise, a generated case split retains the original pure scalar loop at D=0
and evaluates division/remainder only at D!=0. At zero the source unsigned exit
cannot be taken; final output stores never execute. The retained backedge has
no progress metadata, and inconsistent function `mustprogress`/`willreturn`
attributes are removed. A saved progress flag after lowering an opaque source
operation supplies no new source nonzero fact. This split preserves source
behavior; it is not a termination cap or an early return.

The existing freeze of selected SSA operands keeps the source entry comparison
and arithmetic consistent for undef choices. It changes no defined arithmetic.
No pointer, lifetime, field authority, kernel contract, verifier budget or
annotation changes. An independently checked global with a possible zero
argument can still reject for its preserved infinite path; a positive test
caller does not establish a whole-image argument fact.

[Focused results and CSV](../../experiments/u-imports/mixed-subtraction-20261012.md)
record the original global rejection, a positive static diagnostic's 1,026
separate-native matches, and withdrawal of an initial candidate that erased zero.
