# Narrow the scheduler divider's normalization work

Question: can counting leading zeros in the divisor's upper32 bits remove
64-bit constants and spills from the two-digit accounting divider?

Setup: the retained RT scheduler object, with the previous complete-product
and two-digit division prototypes composed. Compare ordinary verifier/JIT
dumps and separate native/compiled KVM arithmetic on identical inputs.
Timing studies remain stopped. No product or kernel changes.

Result: `cputime_adjust` drops **402→394 instructions,1309→1266 JIT bytes**.
Four64-bit threshold constants disappear. Stack accesses fall28→26, while
spill slots stay10. Frame size does not improve. The standalone full-result
fixture with no explicit BPF CPU instead grows932→973B; the saving is specific
to this BPFv3 quotient-only component.

All65,536 KVM quotient/remainder pairs match native, covering every normalization
shift0–31. A million host pairs match too. The existing group-switch controller
and final functional controls are recorded in the analysis and CSVs.

What it teaches: use the existing wide-divisor guard to work on the upper
word, then shift the full divisor once. Repeated comparison/selection code,
word division, protected reads and register saves remain. No speed or
few-nanosecond claim follows from instruction counts.

The borrowed image retains its historical2048-subprogram cap, versus upstream
parent256. No check/limit changes here; loads are diagnostic pending a coherent
256-cap replay. No new source execution count or active-set growth is claimed.

[Analysis](analysis.md), [exact U/V/P/RT shape](handoff.md),
[body counts](selected.csv), [all instructions](instructions.csv),
[machine edits](machine-edits.csv), [reproduction](reproduce.md).
Raw: `results/proto-sched-division-normalization-20261016-01/`.

Finished raw output was retired after analysis/CSV push and zero readers;
[retirement record](cleanup.md). Owned `.build` trees remain0.
