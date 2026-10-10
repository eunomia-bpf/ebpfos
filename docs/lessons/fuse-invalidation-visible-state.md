# An invalidation reply did not establish pathname withdrawal

Cache invalidation must be judged by the resulting visible namespace, not solely by notification returns. A pathname may remain cached after a targeted notification fails, even when an open object is retained and other notifications succeed.

## What happened

On 2026-08-08 [06c1a361](https://github.com/eunomia-bpf/ebpfos/commit/06c1a361) recorded entry/inode notification-order changes after an O_PATH-held object still yielded entry `-ENOENT`; its host gate passed but KVM remained decisive. [c764e37d](https://github.com/eunomia-bpf/ebpfos/commit/c764e37d) records preflight05: all three entry notifications returned `-ENOENT`, the withdrawn pathname stayed visible, and the backing-open counter did not rise, showing no fresh lookup. [The historical decision](https://github.com/eunomia-bpf/ebpfos/blob/c764e37d/docs/tmp/2026-08-07-spindle-rq2-fuse-epoch-fallback.md) used the pinned upstream connection-epoch notification after targeted `-ENOENT`, retaining inode invalidation and the visible-path/engagement oracles.

That commit reports fifteen host analyzer tests and explicitly leaves a fresh KVM preflight pending. This lane did not rerun or claim it.

## Root cause

The cached dentry remained usable after targeted invalidation did not find the expected entry. Notification status alone did not establish a new lookup or source-equivalent withdrawal.

## Options and trade-offs

Ignoring `-ENOENT` is low effort but preserves stale visibility. Reordering targeted notifications preserves narrow scope but had not established the required state. The configured upstream connection epoch invalidates a wider cache population with additional relookup cost and avoids project emulation. Visibility and engagement checks remain necessary. This is historical FUSE baseline semantics, not an eBPF component-runtime route; P4/P5 need actual effect/state preservation and stock admission separately.

## Decision and rule location

The historical baseline owned source-equivalent cache transitions; [design P4/P5](../design.md) owns observable behavior and effects, and [AGENTS.md](../../AGENTS.md) owns honest pending versus executed evidence.

## Notice it early

After notification, check withdrawal/republication and whether the next access reaches a fresh lookup; retain each status rather than accepting one combined success.

## Related lessons

[live object ownership](live-object-ownership.md), [workload oracle boundaries](workload-oracle-boundaries.md), [effect ledger retirement](effect-ledger-retirement.md).
