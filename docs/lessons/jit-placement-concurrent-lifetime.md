# Placed code and fault lookup records outlived their retirement check

Replacing or freeing JIT text is unsafe while a concurrent caller can still execute it or consult its fault metadata. A probe's own success token can coexist with a kernel crash.

## What happened

On 2026-09-20 [564dda32](https://github.com/eunomia-bpf/ebpfos/commit/564dda32) ran three CPUs inside a program while placing it repeatedly. `results/jit-place-concurrent-unfixed-kvm-20260920/` contained three oopses although the probe reported success. The kernel repair at `20f282c95` delayed retirement of both the copied text and its kallsyms entry used for exception lookup. The corrected raw run, `results/jit-place-concurrent-kvm-20260920/`, reported 200 placements, three runners and zero failures, with no Oops.

[f18e73b8](https://github.com/eunomia-bpf/ebpfos/commit/f18e73b8) repeated twenty placements of a 1,345-function forest while three callers faulted through its 1,344 exception entries (`results/jit-place-forest-concurrent-kvm-20260920/`). These historical modified-kernel tests establish bounded concurrent behavior of that retired placement mechanism, not whole-kernel replacement or today's stock execution.

## Root cause

The old path freed or unhooked resources before readers finished using them. Text lifetime and metadata lookup lifetime were both required; publication alone drained neither.

## Options and trade-offs

Immediate freeing minimizes retained memory but permits use after retirement. Keeping every version forever avoids that race at unbounded memory cost. Quiescent retirement preserves whole-call versions and retains text plus metadata until the relevant users finish; it costs grace-period latency and temporary storage rather than per-call accounting. This fits today's switching design, while the private placement/cache architecture itself is retired. Scaling a forest tests mechanism cost, not Linux workload speed.

## Decision and rule location

[Design Safety](../design.md) owns whole-call epochs and retirement after quiescence; [AGENTS.md](../../AGENTS.md) excludes a private code cache and requires honest raw failures. [Publication versus retirement](px1-rcu-publication-retirement.md) covers the general protocol distinction.

## Notice it early

Keep callers active on other CPUs during replacement and exercise fault lookup during drain. Inspect the whole guest log for Oops/BUG alongside the probe result; retain the failing run as evidence.

## Related lessons

[JIT fault-fixup placement](jit-fault-fixup-placement.md), [RCU publication and retirement](px1-rcu-publication-retirement.md), [effect retirement](effect-ledger-retirement.md).
