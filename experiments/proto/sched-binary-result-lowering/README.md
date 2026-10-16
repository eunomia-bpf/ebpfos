# Use existing binary call results directly

Question: can the previously measured try-lock conversion be removed by a
name-independent compiler rule, while preserving the composed scheduler object?
This integrates the [existing prototype](../sched-lock-body-cost/handoff.md);
there are no new timings.

Setup: retained RT137 scheduler originals, shared scan/pointer/initializer
changes, ordinary LLVM18 BPF emission and four KVM guests. The matching native
ELF and every JIT instruction are compared directly.

Result: `raw_spin_rq_trylock` shrinks **146→141 JIT bytes,41→39 static
instructions**. An existing exact[0,2) call-result range permits truncation to
one bit instead of materializing another Boolean. All141 other non-driver
functions match after call relocation;143 functions and372 writer declarations
remain. Six complete-object loads pass. The same135 bindings (93 logic/42
stubs) switch under BusyBox,0 observers/errors,540 matching entry records.

What it teaches: this removes a small conversion, not the remaining per-CPU
instruction ABI. The complete ledger has39 compiled versus15 native static
instructions. No source native call, NULL check or state effect is removed.
No new speed, actual try-lock hit or full-module execution is claimed.

The retained diagnostic image has a historical2048-subprogram cap, upstream
parent256. This change alters no check or limit; a compliant-image replay is
still required. WK's newer compiler refuses this member before verification
at typed write authority; this experiment does not cure that refusal.

[Analysis](analysis.md), [U/V/P/RT handoff](handoff.md),
[instruction ledger](origins.csv), [all machine instructions](instructions.csv),
[admissions](admissions.csv). Raw: `results/proto-sched-binary-result-lowering-20261016-01/`.

Finished raw output was retired after publication and zero readers;
[retirement record](cleanup.md). Owned `.build` trees remain0.
