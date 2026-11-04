# Full-width scheduler division with two quotient digits

Question: can the remaining64-round divide in admitted `cputime_adjust` be
replaced on its nonfaulting domain with ordinary word arithmetic, including
nonzero high halves? Earlier prototypes handled zero-high inputs only.
Timing studies remain stopped.

Setup: the same retained RT137 object, LLVM18, actual native/JIT/caller machine
code and separate native/compiled KVM arithmetic runs. The old divider remains
for inputs outside the new arithmetic path. All compiler work stays here.

Result: two32-bit quotient digits, each corrected at most twice, use **two
word divides**. Inlining passes normal verification and removes the helper
call/frame. Conservative machine-CFG instruction bounds for a returning wide
division path fall **1936→320**, native60. These bounds ignore scalar branch
correlations; they are not timings or sampled instruction counts. Caller
spills grow7→10 slots and JIT614→1343B; the nonfaulting path skips the old loop.

All **65,536 KVM quotient/remainder records match** the separate native oracle,
including50,320 normalized wide cases. A million host cases and8,454,176
small-word exhaustive cases match too. Seven damaged recurrences refuse.
Ten complete scheduler-object loads pass. The same135 bindings(93 logic/42
stubs) switch under BusyBox with one journal,0 observers/errors and540 matching
entry records. No new function hits, active-set growth or Linux-state
differential is claimed.

What it teaches: the wide divide can avoid bit iteration without a new
instruction or a verifier change. Inlining removes a call but increases spills.
Normalization, corrections, partial products and protected reads still leave a
substantial native code gap; the few-ns target is unproved. No runtime cost is
inferred from instruction counts.

The retained image still has its historical2048-subprogram cap; upstream
parent256. No limit/check changes here, but these are diagnostic loads and
require a coherent256-cap replay. WK's latest completed table admits this
member, closure incomplete; its newer object/image is not replayed here.

[Analysis](analysis.md), [arithmetic argument](arithmetic.md),
[U/V/P/RT shape](handoff.md), [machine paths](paths.csv),
[all instructions](instructions.csv), [reproduction](reproduce.md).
Raw: `results/proto-sched-wide-digit-division-20261016-01/`.

Finished raw output was retired after push and zero readers;
[retirement record](cleanup.md). Owned `.build` trees remain0.
