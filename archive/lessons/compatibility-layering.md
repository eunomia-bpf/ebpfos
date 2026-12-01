# L1/L2/L3 compatibility layers changed the proof goal

The old layering separated a generic kernel substrate, runtime composition and compatibility or clean components. Its arena tier could isolate translated code while leaving Linux object types and memory semantics unproved.

## What happened

The [pre-end-state implementation](../history/2026-10-06-implementation-before-end-state.md), [core design](../history/before-end-state/core-design.md) and [zero-C architecture](../history/before-end-state/zero-c-architecture.md) record the October compatibility route and its assumptions. The core study states that arena compatibility provides isolation rather than verification of in-arena types or Linux semantics. On 2026-10-06 [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) replaced the design with the end state; [the removal record](../history/2026-10-06-transitional-removal.md) documents deleted arena adapters and compatibility routes.

## Root cause

Inference: dividing work into layers allowed the intermediate isolation guarantee to stand in for the stronger typed-access guarantee. The useful separation of policy from generic substrate became mixed with a transitional memory representation.

## Options and trade-offs

Arena compatibility is attractive for pointer arithmetic and prototype execution, but confinement alone does not establish per-object bounds, lifetime, field authority or native fault behavior. Hand-written clean components simplify verification but lose automatic compilation of Linux. Generic policy-free L1 plus compiled runtime and typed accesses preserves the end-state contract, at the cost of solving the stock memory-model gap. No compatibility tier supplies a demonstrated near-native performance result.

## Decision and rule location

[Design Required properties and Not part of the design](../../docs/design.md) retain generic substrate work and remove arena compatibility tiers. [CONTRIBUTING.md](../../CONTRIBUTING.md) limits kernel changes to policy-free, upstreamable L1.

## Notice it early

For each claimed guarantee, name the actual verifier pointer class and what accesses it proves. Separate isolation from type, bounds, ownership and Linux equivalence.

## Related lessons

[arena confinement](../history/lessons/arena-confinement.md), [typed memory model](typed-memory-model.md), [native imports](native-imports.md).
