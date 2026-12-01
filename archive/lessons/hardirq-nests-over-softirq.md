# Hard interrupts can arrive during softirq processing

The recorded failure or scope limit shows why hard interrupts can arrive during softirq processing.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

A real KVM hard hrtimer ran the compiled arithmetic component 1,024 times
without mismatches. Every call had hardirq state, IRQs disabled and preemption
disabled; four also had the softirq state bit. The initial report rejected
these four callbacks by assuming mutually exclusive contexts. That assumption
was wrong: hardirq nests over interrupted softirq execution. The corrected
prototype checks its actual hardirq and IRQ-state requirements.

A non-sleepable socket-filter entry is accepted, and a sleepable flag for that
type is rejected, but neither establishes a verifier token for inherited IRQ
disable state. End-state context typing remains in `docs/design.md` P7/P8.
Evidence: `archive/experiments/proto/archive/native-abi/interrupt-component/README.md`, compressed raw
output and corrected report in `results/px3-interrupt-20261010-02/`.

## Root cause

The recorded failed assumption treated interrupt context bits as mutually exclusive.

## Options and trade-offs

Rejecting every softirq bit is simple but excludes valid nested hardirq execution. Checking required hardirq, IRQ and preemption facts preserves Linux nesting with little prototype effort. It does not manufacture verifier IRQ tokens; inherited context and performance require their own controls.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Test nested context bits and the actual required state, not one exclusive label.

## Related lessons

[execution context](../../docs/dev/lessons/execution-context.md), [percpu delta](percpu-delta.md).
