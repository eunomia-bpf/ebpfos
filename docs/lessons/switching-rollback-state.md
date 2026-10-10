# Rollback from a stale snapshot lost completed work

Restoring pre-switch bytes after an aborted update can undo completed calls or discard inputs that arrived during drain and migration. Switching back is another current-state transition.

## What happened

The era already contained a bounded retention control: on 2026-10-02 [c3347490](https://github.com/eunomia-bpf/ebpfos/commit/c3347490) closed native pipe read/write gates and the epoch-zero root gate, observed byte B buffered, rejected a first publication with no admitted provider, and read that same byte after abort/resume. The [runtime record](../history/runtime-before-end-state/README.md) and `results/kvm-test-20261002T031655Z/component-native-drain/` retain `NATIVE_STATE_ROLLBACK_PASS buffered=1 restored=B gates=3`; the eight-test aggregate passed. This tests state retention without publishing a pipe provider; it records no stale-snapshot loss or complete compiled switching proof.

The 2026-10-07 [M2 model history](../history/m2-closure-measurement-rounds.md), raw `results/m2-switching-preservation-20261007.tar.gz`, records counterexamples for stale arrival rollback, queue snapshot overwrite and stale progress. [Migration-values](../idioms/migration-values.md) distinguishes retained current fields from removed-field defaults. [Switching obligations](../idioms/component-switching.md) requires rollback from post-drain state, serialized arrivals and no duplicate effects. These are conditional diagnostics; no full compiled switch is claimed.

The 2026-10-10 native KVM [rearming rollback report](../../experiments/proto/rearming-work-rollback/README.md), committed in [a0c636c5](https://github.com/eunomia-bpf/ebpfos/commit/a0c636c5), supplies a further negative control: restoring an early snapshot and resuming duplicated one effect although the final counter was 64. A separate effect record caught the duplicate in `results/px1-rearming-rollback-20261010a/console.log.gz`. This is bounded native evidence, not external I/O recovery or compiled switching proof; this lane did not rerun it.

## Root cause

Inference: update transaction state was confused with ordinary ongoing kernel state. A saved checkpoint is not authoritative after real work has completed.

## Options and trade-offs

Restoring a whole snapshot is easy but loses Linux-visible progress. Logging only update-owned unpublished changes or staging new storage costs memory and journal effort, preserving current old state on abort. Draining and serializing arrivals avoids torn versions but needs liveness and context proof. Inverse migrations must refuse information-losing reversals or use justified defaults. This fits P4/P5; performance requires measured drain latency.

## Decision and rule location

[Design Safety rollback](../design.md) and [switching obligations](../idioms/component-switching.md) own the protocol; no extra gate is added.

## Notice it early

Inject aborts after completed calls and during new arrivals. Compare operation multiplicity, queues and abstract state, not just the binding pointer.

## Related lessons

[switching proof scope](switching-proof-scope.md), [effect ledger retirement](effect-ledger-retirement.md), [live object ownership](live-object-ownership.md).
