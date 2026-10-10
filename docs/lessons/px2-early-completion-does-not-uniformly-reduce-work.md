# Early completion does not uniformly reduce verification work

Fewer calls after completion can reduce executed work without uniformly reducing
the stock verifier's exploration. Final-state agreement also does not establish
that omitting repeated volatile effects is a faithful source transformation.

## What happened

The [early-completion prototype](../../experiments/proto/bpf-private-continuation-early-stop/README.md)
compared fixed and stop-on-completion outer loops at step sizes 1/4/16/40 in
one stock Linux 7.1.8 #10 KVM guest. LLVM 18.1.3/BPF v3 emitted direct static
calls over initialized 24-byte private stack continuations. Each stopped form
checks cursor against end after the call, so count zero still makes one call.
The same finite outer ceilings remain in both forms; stock budgets are unchanged.

One-visit fixed/stop forms admitted at 106,431/65,222 processed instructions:
a reduction of 41,209, while total states rose from 3,032 to 3,163 and peak states
from 268 to 290. Four-visit forms admitted at 189,535/193,363: an increase of
3,828, with total states 7,058/7,170 and peak states 401/410. All sixteen- and
forty-visit forms exhausted work at 1,000,001. Their counters describe explored
prefixes, not eventual verification cost. None reports a memory-access rejection
or starts independent global recurrence validation before exhaustion.

All 32,768 native and 16,384 admitted BPF final-state comparisons matched for
counts 0–255 and the two recurrence cohorts, two target distributions and four
walk patterns. Rejected forms never executed. Raw remains compressed under
`results/proto-bpf-private-continuation-early-stop-20261010/`; the report and
adjacent CSVs retain the verdicts, paired counters, code comparisons and counts.

## What the controls separate

Step/dispatcher instruction bytes and relocations are identical within each
pair. Stopped entries have 33 BPF slots versus 34 fixed, and admitted entry JIT
code shrinks from 173 to 165 bytes; native entry code grows from 131 to 150 bytes.
Frames and physical pointer arguments stay unchanged. The outer control-flow
change is therefore measurable without changing the callee bodies or granting
an independent verification budget. Successful logs discard detailed paths,
so these aggregates do not identify a particular pruning mechanism.

The source step writes the volatile result even when the continuation is already
complete. Early stopping omits those repeated writes. The measured final fields
match, including count zero with a nonzero initial result, but the volatile-write
history is different and was not observed. Removing that history is not a
automatically justified Linux lowering.

## Consequence

Measure control-flow alternatives against stock work and state counters; neither
fewer runtime calls nor smaller static code establishes a verification benefit.
Keep the source's observable effects in the correctness argument before omitting
completed steps. A completion result returned by the step is a separate control
worth measuring, rather than assuming the caller's volatile reloads are free.

[Design Execution and Verification](../design.md) own faithful bounded steps
and unchanged stock semantics. This prototype supplies no BPF timing, general
step-size threshold, intermediate-effect/fault/concurrency or lock/IRQ/RCU proof,
product rule, source-function admission credit or WK gain.

Related: [private bounds and nested work](px2-private-continuation-preserves-bounds-but-nests-work.md),
[public cursor domain](px2-bpf-continuation-needs-cursor-domain.md),
[work counters and states can diverge](px2-static-pointer-dispatch-work-and-states-diverge.md).
