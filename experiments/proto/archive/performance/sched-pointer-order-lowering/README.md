# Resolve pointer order before calls

Question: can the compiler recognize the previously measured two-pointer
shape automatically, keep its source type annotations, and compose it with
the other instruction reductions in RT's linked scheduler object?

Setup: a generic C++ LLVM rule in final component preparation. It recognizes
complementary pointer selections with one condition, available inputs and
both results live across a call that consumes a selected pointer. It chooses
both pointers at one branch/join before the original effects. This is
integration of the [earlier named prototype](../../../../../archive/experiments/proto/archive/performance/sched-lock-body-cost/README.md),
not a repeat timing study. Compare every linked JIT body and the matching
native machine code in KVM, then switch the composed object under BusyBox.

Result: the rule finds one pair, `double_rq_lock`. Its JIT falls from 301 to
266 bytes, 76 to 66 static instructions, three spill slots to zero. Both
native lock calls, all preemption operations, NULL checks and stores remain.
All other 136 original bodies match after call relocation. The composed
bit-search/constant-division/pointer-order object has 143 JIT functions and
23,214 JIT bytes. It passes eight complete-object load requests across five
KVM guests and switches the same 135 entries together, with zero observers
and all 540 entry/prefix checks matching. No new per-call timings.

What it teaches: making pointer order explicit removes ten instructions and
the saved scalar state. It does not remove required contracts. The remaining
38 static instructions over native are listed individually and by source;
20 come from the existing per-CPU instruction ABI alone. No instruction-count
to nanosecond conversion or few-nanosecond parity is claimed.

The retained execution image has the historical **2,048-subprogram cap**,
confirmed in its actual `add_subprog` machine code, versus upstream parent's
256. We change no verifier check or limit. These are diagnostic L1 results,
not an upstream-limit replay, even though each object has fewer than 256
functions. [Analysis](analysis.md), [remaining instructions](remaining.csv),
[every resulting lock instruction](ordered-instruction-origins.csv),
[all bodies](bodies.csv), [load receipts](admissions.csv),
[RT/U/V/P handoff](handoff.md), [reproduce](reproduce.md).
Raw: `results/proto-sched-pointer-order-lowering-20261016-01/`.
