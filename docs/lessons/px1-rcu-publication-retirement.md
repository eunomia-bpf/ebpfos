# Publishing a binding is not retiring the old version

The recorded failure or scope limit shows why publishing a binding is not retiring the old version.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

Four-vCPU native KVM measurements put entry publication at 30–250 ns and
RCU retirement at 35.89–207.75 ms (32 replacements under four-thread load).
Zero mixed markers and zero calls after retirement were observed in
60,650,745 calls. Raw: `results/px1-rcu-20261010c/console.log.gz`.

The ordinary-call control contains RCU read-side operations and an indirect
binding; it cannot substantiate the zero-per-call-cost direct binding in
`docs/design.md` (Safety and Performance). Host timing noise also overwhelms
a precise overhead estimate. The experiment distinguishes publication from
retirement, and bounded observations from a protocol proof.

## Root cause

Inference: publishing a new pointer and waiting until no old reader can execute are different events.

## Options and trade-offs

RCU supplies a useful native retirement baseline with read-side cost and long noisy waits. Direct compiled binding can avoid ordinary lookups/counters, but needs complete quiescence and context proof. This is more runtime/discovery effort under P5/P6; finite native calls do not prove arbitrary schedules or stock eBPF switching.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Measure publication and final retirement separately, including sleeping and interrupted readers.

## Related lessons

[px1 direct binding retirement cost](px1-direct-binding-retirement-cost.md), [effect ledger retirement](effect-ledger-retirement.md).
