# U / V / P / RT handoff

U: the repeated-NULL-check pipeline removes an IR check but supplies no
reliable speed win. Physical address guards and the eight-byte spill remain.
The divisor-one branch is a small, conditional win:1.2–2.1ns on the measured
large-value NONE/LINEAR cases; small values are mostly neutral, and larger
divisors are unmeasured. Preserve the original division on the other arm.
Do not select either transformation by a function name or static check count.

V: all compiler forms independently admit with ordinary limits and the same
write declarations, including RT's non-sleepable entry context. No pointer
type, nonnull assumption, trust, lifetime, source permission or budget changes.
Removing a source-redundant NULL comparison does not remove the JIT's guarded
record accesses. Those require a stronger, valid representation and caller
proof; these timings provide none. The current119 table retains all352 rows.

P: per-CPU address lookup and guarded record accesses remain the main combined
gap in these six bodies. `effective_cpu_util` costs12.5ns versus4.84ns native;
the source-level native-call count is zero, so do not call this native-boundary
overhead. A helper-call site count is not a dynamic invocation count. Whole119
has five native-call roots; the two still-never-timed roots are
`__cond_resched_lock` and `balance_push_set`. Historical `cputime_adjust` wide
arithmetic is the larger prior measured candidate and now belongs to this set;
retime it before transferring its old price or optimizer gain.

RT: your exact published119-original ELF and352-row field table were captured
against the published hashes, loaded three times and executed for all six
functions on the same native diagnostic image. All607,680 recorded timed calls
match native returns/state. Six call interfaces and instruction bodies match
the prior106-root baseline; whole-library layouts/timings remain distinct.
All six are already in your116-active group, with no BusyBox observations in
either version. This adds controlled body evidence and zero live bindings.
Your one journal, publication, quiescence and rollback remain the shared path.

Current119 historical coverage is98;21 lack controlled body timings, including three
always-trapping entries. The complete inventory, frames and missing cases
are committed. [Analysis](analysis.md), [current costs](current-119-summary.csv),
[coverage](current-119-coverage.csv), [whole119 census](current-119-ir.csv).

RT subsequently [published118 active entries from121 originals](../../../../../../experiments/rt-live/timed-group-analysis.md), retaining the116-entry group. This report does not remeasure that later object/image.
