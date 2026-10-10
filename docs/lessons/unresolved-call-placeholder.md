# An unresolved call placeholder executed as a self-call

A relocation record is not an implementation of a call. Leaving an executable placeholder in a runnable image can send control to a valid-looking but meaningless target.

## What happened

On 2026-09-23 [commit 1dde60df](https://github.com/eunomia-bpf/ebpfos/commit/1dde60df) documented launch_result=-5 at a pseudo-call with imm=-1, whose computed target was itself. [The full frontier analysis](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/20260923-successor-kfunc-neg5-frontier.md) counted 426 deferred numeric-iterator calls and no executing provider. Raw: `results/selfhost-successor-head-6b955be-kvm/`. [commit 5fcb1ae1](https://github.com/eunomia-bpf/ebpfos/commit/5fcb1ae1) replaced them with a constant nonnull R0; [commit b04696bc](https://github.com/eunomia-bpf/ebpfos/commit/b04696bc) withdrew that substitution in favor of real executed bindings. The archived analysis retains its earlier proposed constant lowering; that proposal is not current policy or an executed Linux equivalence proof.

## Root cause

The image admitted deferred records into execution without a binding, and the old executor interpreted their generic pseudo-call encoding. Inference: liveness analysis of one return channel was then mistaken for preservation of the callee’s complete contract.

## Options and trade-offs

Refusing an unresolved call reduces runnable coverage but is honest. A constant return is cheap and may match one consumer, yet omits iterator state, limits and cleanup. Real stock-loaded compiled callees preserve those obligations at higher closure/linking effort. A private executor or transplanted JIT cache is prohibited today; no measured application speedup makes the placeholder valid.

## Decision and rule location

[Design P2–P4](../design.md) requires complete compiled dependencies and [AGENTS.md](../../AGENTS.md) forbids synthetic execution engines and structure hiding. This frontier remained short of BusyBox execution.

## Notice it early

Follow every relocation to its actual loaded target and behavior. Reject unresolved executable sites during preparation; test callee state and cleanup as well as return-value use.
