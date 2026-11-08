# Pure subtraction with counters of different widths

The generic C++ rule in [subtraction_loops.h](../../../tools/componentizer/idioms/subtraction_loops.h)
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

The first lowering stage may capture the original loop's progress promise
with `source_loop_progress.h`. It accepts only one-block source loops whose
loop metadata says `llvm.loop.mustprogress` and whose instructions are pure
PHIs, arithmetic, casts, comparisons, selects and branches (debug records
excluded), or operations on an exclusively private scalar stack word.
That word must be a single fixed integer allocation; every address use must
be an ordinary nonvolatile, nonatomic scalar load/store, a debug/lifetime
record or a checked empty operand binding. Aliases, escaping addresses and
unknown uses refuse. The empty binding has no machine instruction, side
effect, unwind or stack-alignment effect; every pointer operand is indirect
private scalar storage, and every output is tied to an input of its exact
scalar type. Memory clobbers and other operand shapes refuse. Ordinary calls,
shared memory and other effects still refuse, even when a later pass could
erase them. This audit runs before section, assembly and effect
lowering. Its fact stays on the source backedge for the subtraction rule.

In a source-pure loop, zero D cannot make observable progress or take the
unsigned exit. An infinite execution at zero violates that original LLVM
progress promise and lies outside the source-defined domain. The summary
may therefore use division directly, as for a source nonzero proof. This is
not a clock-field range assertion or a new argument/field annotation. A late
progress flag, a function-only promise, an unpromised source loop or an
effectful source iteration supplies no such fact: their zero path remains.
The [clock regression check](../../archive/experiments/u-imports/clock-progress-20261012.md)
records two captured source facts and checks an erased-effect counterexample.
The [private-word control](../../archive/experiments/u-imports/private-loop-progress-20261013.md)
adds the source's private operand-binding case. Its original division body
admits in a same-image compiler pair, with 2,050 separate-native matches;
observable/escaping controls refuse. Private scalar memory does not supply
observable progress in an infinite execution. Its final output store stays
after source completion and retains its existing checked argument contract.

The existing freeze of selected SSA operands keeps the source entry comparison
and arithmetic consistent for undef choices. It changes no defined arithmetic.
No pointer, lifetime, field authority, kernel contract, verifier budget or
annotation changes. An independently checked global with a possible zero
argument can still reject for its preserved infinite path; a positive test
caller does not establish a whole-image argument fact.

[Focused results and CSV](../../archive/experiments/u-imports/mixed-subtraction-20261012.md)
record the original global rejection, a positive static diagnostic's 1,026
separate-native matches, and withdrawal of an initial candidate that erased zero.
