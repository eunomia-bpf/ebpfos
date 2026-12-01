# Failed quiesce left an earlier gate closed

Closing several admission gates is a stateful operation. If a later close fails, treating quiesce as wholly unsuccessful can skip cleanup and leave existing calls blocked indefinitely.

## What happened

On 2026-10-02 [cfcd1fe3](https://github.com/eunomia-bpf/ebpfos/commit/cfcd1fe3) repaired `ebpfos_runtime_replace`: a failed quiesce now invokes resume because one gate may already have closed, and the callback tolerates no gate being held. Its [contemporaneous STATUS](https://github.com/eunomia-bpf/ebpfos/blob/cfcd1fe3/runtime/STATUS.md) reports eight real four-vCPU KVM tests passing, including quiesce failure before/after acquisition; raw `results/kvm-test-20261002T034752Z/` and `results/r-quiesce-failure-kvm-test.log`. [The archived runtime protocol](../history/runtime-before-end-state/README.md) retains this rule and candidate cleanup on failed admit/quiesce/export. It also distinguishes native-owner and root gates, which drain different callers. Historical native handoff is retired; no full compiled switching proof is claimed.

## Root cause

The runtime set its `quiesced` flag only after the callback returned success. A failure could therefore bypass normal resume despite partial gate acquisition. The API treated failure as absence of state change.

## Options and trade-offs

Assuming an all-or-nothing callback is simple but requires every implementation to roll back its own partial acquisition. Recording acquired gates precisely or invoking an idempotent resume after failure adds small protocol effort and preserves old-epoch liveness. Blindly reopening unrelated gates could violate another migration's exclusion, so cleanup must remain scoped to this operation's actual ownership. Retrying from stale state risks losing work; abort retains completed old-state effects. These choices do not weaken stock admission and fit today's compiled quiescence/rollback protocol. Drain latency is a separate performance cost requiring measurement.

## Decision and rule location

The historical runtime used resume on failed quiesce and retained original failures. [Design component switching and safety](../../docs/design.md) owns atomic replacement, quiescence and rollback; [CONTRIBUTING.md](../../CONTRIBUTING.md) separates scoped KVM checks from proof. Current compiled runtime must preserve the same cleanup obligation without native/eBPF coexistence gates.

## Notice it early

Inject failure before the first gate and after each successful acquisition. Confirm the old epoch and blocked callers resume, while unrelated migrations remain excluded. Inspect cleanup ownership on every early exit.
