# Machine instruction results need different verifier contracts

The recorded failure or scope limit shows why machine instruction results need different verifier contracts.

## What happened

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

The instruction prototype executed IRQ save/restore, RDMSR and a GS self-pointer
load in ring-0 KVM. A separate stock-verifier KVM control admitted matched IRQ
save/restore, rejected missing/forged tokens, and rejected dereferencing MSR and
Linux `this_cpu_off` scalars. Existing scalar-pointer facts in `docs/lessons.md`
apply; the new cost experiment does not bypass them.

Measured emitted-call medians were 18.72, 127.63 and 5.38 virtual TSC ticks;
these include ABI glue, and host scheduling causes large outliers. They are
not core cycles or costs of the product JIT. A real section base still needs
pointer bounds and a CPU lifetime contract. IRQ save/restore needs the stock
stack token. Source macros can contain several machine instructions.

Evidence: [instruction prototype](../../experiments/proto/koperation-instructions/README.md), compressed `results/px3-koperations-20261010-01/`. The halted-guest transport trap has its own related lesson.

## Root cause

Inference: integer machine results, pointer capabilities and saved IRQ-state tokens cannot share one abstract contract.

## Options and trade-offs

A scalar result is cheap and permits arithmetic but no dereference. A true typed base needs source address, bounds and CPU lifetime; an IRQ pair needs the stock token protocol. Contract-specific proofs cost effort, fit P3/P4/P7 and keep budgets unchanged; emitted-call timing includes glue and host noise.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Separate scalar observations, producer provenance and token pairing in stock controls.

## Related lessons

[percpu delta](percpu-delta.md), [typed memory model](typed-memory-model.md), [performance attribution](performance-attribution.md), [kvm halt marker](kvm-halt-marker.md).
