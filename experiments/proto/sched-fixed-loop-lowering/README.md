# Group exact initialization loops

Question: can the previously measured four-iteration initializer shape become
a generic final compiler rule and compose with the current linked object?
This integrates a known shape; it does not repeat its timing study.

Setup: extend the existing finite-effect loop pass. ScalarEvolution must
prove the exact trip count, divisible by four; the single-block loop must
contain stores, allow duplication, and fit a small code-size budget. Keep
all source iterations, volatile writes, bit operations and barriers. Compare
native, before and after machine code in KVM, with normal load checks.

Result: one matching loop, `init_rt_rq`. All100 source iterations remain,
in25 groups of four. JIT202→332B; its code-derived non-NULL returning path
falls1939→1464 x86 instructions, versus714 native. Static function size grows
59→97 instructions; no new latency claim. There are no native calls, spills,
external saved loop state or new execution escape in this body.

The composed object retains137 original bodies /372 writer rows,143 JIT
functions, and the same135 supported bindings. Six complete-object loads in
four KVM guests pass on the retained diagnostic image. BusyBox whole-set
switch/rollback passes with0 observers,0 errors and540 matching entry/prefix
checks. The initializer's only native caller is boot-time `sched_init`; this
adds no post-publication hit count, differential coverage or new active entry.

What it teaches: grouping reduces repeated loop/word-address instructions
without fully expanding100 iterations. It spends130 bytes, retaining optsize;
explicit no-unroll directives and size-minimizing functions stay unchanged.
Instruction-ABI result clearing and explicit bitmap addressing remain large
code costs. Few-nanosecond parity remains unproven.

[Analysis](analysis.md), [every initializer instruction](initializer-instructions.csv),
[derived paths](paths.csv), [remaining work](remaining.csv),
[all body changes](changes.csv), [loads](admissions.csv),
[RT/U/V/P handoff](handoff.md), [reproduction](reproduce.md).
Raw: `results/proto-sched-fixed-loop-lowering-20261016-01/`.
The unchanged image has the historical2048-subprogram cap; these are L1
diagnostics, not an upstream256-cap replay.
