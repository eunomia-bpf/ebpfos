# Direct binding and retirement are different performance questions

The recorded failure or scope limit shows why direct binding and retirement are different performance questions.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

Native Linux static calls measured 8.766 TSC ticks/call versus 8.438 direct;
adding RCU read-side protection measured 18.200. Median paired increments
were 0.338 and 9.751 ticks. Patching cost 11.47–362.06 ms, before a further
grace period. Evidence: `results/px1-static-call-20261010a/console.log.gz`.

Guest preemption/IRQ masking left large host scheduling outliers; all are
reported. 169,776,718 calls saw no mixed/late versions, but this native API
does not implement zero-cost quiescent detection or prove eBPF switching.
`docs/design.md` Performance and Safety own those separate requirements.

## Root cause

Inference: cheap ordinary direct dispatch and expensive patch/drain work are separate performance properties.

## Options and trade-offs

Native static calls provide a measured shape at low prototype effort but not the complete compiled switching protocol. Per-call RCU adds measurable overhead; zero-cost ordinary calls move proof work to complete quiescence/publication. That fits P5/P6 but remains unproved here; TSC outliers limit causal timing.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Report call, patch and retirement intervals separately with all outliers.

## Related lessons

[performance attribution](performance-attribution.md), [px1 rcu publication retirement](px1-rcu-publication-retirement.md).
