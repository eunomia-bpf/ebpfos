# An unresolved call placeholder executed as a self-call

A relocation record is not an implementation of a call. Leaving an executable placeholder in a runnable image can send control to a valid-looking but meaningless target.

## What happened

On 2026-09-23 [commit 1dde60df](https://github.com/eunomia-bpf/ebpfos/commit/1dde60df) documented launch_result=-5 at a pseudo-call with imm=-1, whose computed target was itself. [The full frontier analysis](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/20260923-successor-kfunc-neg5-frontier.md) counted 426 deferred numeric-iterator calls and no executing provider. Raw: `results/selfhost-successor-head-6b955be-kvm/`. [commit 5fcb1ae1](https://github.com/eunomia-bpf/ebpfos/commit/5fcb1ae1) replaced them with a constant nonnull R0; [commit b04696bc](https://github.com/eunomia-bpf/ebpfos/commit/b04696bc) withdrew that substitution in favor of real executed bindings. The archived analysis retains its earlier proposed constant lowering; that proposal is not current policy or an executed Linux equivalence proof.

The [whole frontier record preserved before October 1 deletion](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260923-successor-kfunc-neg5-frontier.md) distinguishes 190 destroy, 118 next and 118 new sites. The gated runtime declared upstream_jit_binding=None and upstream_compiler_relocations_deferred=True; no iterator provider existed in its portal, operation-symbol or component-provider tables. It was built without the independently verified role-unit set. The record's earlier all-sites R0 liveness argument justified a proposed constant only for its visible consumers, while omitting iterator initialization, bounds, persistent-NULL exhaustion and cleanup. Its final correction explicitly withdrew 5fcb1ae in favor of real execution, with the next four-vCPU workload gate still pending. [6c54c861](https://github.com/eunomia-bpf/ebpfos/commit/6c54c861) then removed the successor generator/executor path on October 1. This inherited failure is included at retirement, not redated as an October 1 execution.

## Root cause

The image admitted deferred records into execution without a binding, and the old executor interpreted their generic pseudo-call encoding. Inference: liveness analysis of one return channel was then mistaken for preservation of the callee’s complete contract.

The runnable image had a declaration that compiler binding remained deferred and no provider implementing that declaration. Inference: the preparation metadata did not prevent the generic executor from interpreting the placeholder as a normal call. Its return-only argument could not establish the absent iterator's complete state contract. [Whole frontier analysis](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260923-successor-kfunc-neg5-frontier.md).

## Options and trade-offs

Refusing an unresolved call reduces runnable coverage but is honest. A constant return is cheap and may match one consumer, yet omits iterator state, limits and cleanup. Real stock-loaded compiled callees preserve those obligations at higher closure/linking effort. A private executor or transplanted JIT cache is prohibited today; no measured application speedup makes the placeholder valid.

## Decision and rule location

[Design P2–P4](../design.md) requires complete compiled dependencies and [AGENTS.md](../../AGENTS.md) forbids synthetic execution engines and structure hiding. This frontier remained short of BusyBox execution.

The October 1 removal retired the deferred successor execution machinery; [Design Loading and linking, Compilation and Verification](../design.md) now requires actual compatible compiled callees and closed target sets. Missing bindings remain compilation/preparation failures. The historical real-JIT binding proposal is not authority to restore a private executor or code cache, prohibited by [AGENTS.md](../../AGENTS.md). [Removal evidence](https://github.com/eunomia-bpf/ebpfos/commit/6c54c861).

## Notice it early

Follow every relocation to its actual loaded target and behavior. Reject unresolved executable sites during preparation; test callee state and cleanup as well as return-value use.

Inspect the actual prepared image for a callable provider and outstanding relocation sites before execution. Test initialization, next/exhaustion and cleanup alongside R0 consumers; an unobserved return does not mean an operation's state effects are unnecessary. [Historical absent-provider evidence](https://github.com/eunomia-bpf/ebpfos/blob/2c22453f63897fbbb1d607c30f1ec3fa21e32bfe/docs/tmp/20260923-successor-kfunc-neg5-frontier.md).
