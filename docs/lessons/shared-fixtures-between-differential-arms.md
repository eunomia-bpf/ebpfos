# Differential arms shared a supposedly independent fixture

Independent direct and selected executions can accidentally use the same physical test object. That violates the intended separation and permits one arm’s state to affect the other.

## What happened

The [August 1 semantic formal-V1 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-formal-v1-review.md) found S15 direct and selected controls referenced one unmanaged physical file despite the frozen disjoint-fixture rule. V1’s operation predicates passed, but that did not establish the full planned claim. Protocol V2 used separate physical files with equal payload and retained cleanup; [the fresh result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-formal-v2-result.md) records the corrected matrix. No source reports a particular cross-arm mutation changing V1’s result.

## Root cause

Path construction reused one object across arms while the oracle assumed independent state.

## Options and trade-offs

Create separate small generated fixtures from the same declared bytes and compare their initial state, at modest setup effort. This requires no copying of canonical IR, BTF or images. Sharing an immutable fixture can be legitimate when declared and when the source workload cannot mutate it; a mutable differential sequence needs independent state or an explicit reset. Stock admission is unaffected, and independent objects alone do not prove source fidelity or performance.

## Decision and rule location

The historical unmanaged control gained independent arm files. [Design Measurement](../design.md), [AGENTS.md Git workflow](../../AGENTS.md) and its execution-evidence rule own matching inputs and shared-state care.

## Notice it early

Record each arm’s device/inode and test whether mutating one arm affects the other. Confirm a stated independence requirement in actual fixture construction.
