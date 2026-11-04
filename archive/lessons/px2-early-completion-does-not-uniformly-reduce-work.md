# Early completion does not uniformly reduce verification work

Fewer calls after completion can reduce executed work without uniformly reducing
the stock verifier's exploration. Final-state agreement also does not establish
that omitting repeated volatile effects is a faithful source transformation.

## What happened

On 2026-10-10 [68b239054](https://github.com/eunomia-bpf/ebpfos/commit/68b239054953e0718a9d37a4deb2394932fbcb3c)
published the [early-completion prototype](../../experiments/proto/archive/loops/bpf-private-continuation-early-stop/README.md), which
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

## Root cause

**Inference:** the additional completion branch changes exploration even when
callee bodies stay identical. The counters establish the direction of each
change, not a particular internal pruning cause. Final-state sampling also
omits a real source effect: repeated volatile writes after completion.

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

## Options and trade-offs

Fixed ceilings retain all fixture calls and volatile writes, at additional
runtime work whose cost was not timed. Early stopping removes empty calls and
shrinks BPF entry code, but changes the write history and regresses four-visit
verification work. Returning completion instead of reloading fields requires
another measured interface comparison and source-effect argument. Adding an
iteration cap or a new verification budget would evade the actual obligation.
A compiler implementation needs effect analysis, count-zero preservation and
continuation/context handling; the fixture supplies only a bounded control.
The design permits faithful bounded steps with ordinary stock checking, not
erasure of Linux-visible effects for a final-value match.

## Decision and rule location

Measure control-flow alternatives against stock work and state counters; neither
fewer runtime calls nor smaller static code establishes a verification benefit.
Keep the source's observable effects in the correctness argument before omitting
completed steps. A completion result returned by the step is a separate control
worth measuring, rather than assuming the caller's volatile reloads are free.

[Design Execution and Verification](../../docs/design.md) own faithful bounded steps
and unchanged stock semantics. This prototype supplies no BPF timing, general
step-size threshold, intermediate-effect/fault/concurrency or lock/IRQ/RCU proof,
product rule, source-function admission credit or WK gain.

## Notice it early

Compare work and states for each step size before assuming a runtime shortcut
helps admission. Inspect empty-step stores and other source events, and retain
count-zero and failed large-step controls. Measure timing separately if speed
is the question.

## Related lessons

[returned completion](px2-returned-completion-admits-private-sixteen-visit-steps.md),
[private bounds and nested work](px2-private-continuation-preserves-bounds-but-nests-work.md),
[public cursor domain](px2-bpf-continuation-needs-cursor-domain.md),
[work counters and states can diverge](px2-static-pointer-dispatch-work-and-states-diverge.md).
