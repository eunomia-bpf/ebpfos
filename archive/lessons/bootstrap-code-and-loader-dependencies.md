# Executing pre-admitted code has fewer dependencies than loading new code

The recorded failure or scope limit shows why executing pre-admitted code has fewer dependencies than loading new code.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

A Linux-admitted two-instruction component's exact 27 JIT bytes returned the
expected value at a minimal KVM guest's first init call, with no in-guest
allocator, tasks, interrupts, verifier or JIT. The loader had already supplied
long mode, mappings, executable text and a stack. This establishes only a
self-contained entry; it is not a Linux boot or a compiled-verifier result.

Linux loading still uses allocation, task/capability state, BTF registrations,
synchronization, timing, randomness and executable text publication. These are
source-audited prerequisites, not experimentally determined earliest boot
points. Mitigation return thunks can be external dependencies of JIT code; the
existing minimal export image was built without mitigations and emitted RET.
Bootstrap architecture remains in `docs/design.md` P8.

Evidence: `experiments/proto/archive/native-abi/bootstrap-precompiled/analysis.md` and compressed
raw output in `results/px3-bootstrap-20261010-02/`.

## Root cause

Inference: executing already-admitted self-contained code and loading a new component have different prerequisite closures.

## Options and trade-offs

Pre-admitted code avoids in-guest loading work but relies on a loader and cannot prove self-hosting. Compiling the actual loader/verifier dependencies takes much greater effort and fits design P1/P8. Stock admission happened earlier; small entry timing says nothing about a Linux boot.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Follow external JIT return thunks, allocator and publication prerequisites before claiming bootstrap completion.

## Related lessons

[zero c donor handoff](../history/lessons/zero-c-donor-handoff.md), [offline cache validity](offline-cache-validity.md).
