# An invalidation reply did not establish pathname withdrawal

Cache invalidation must be judged by the resulting visible namespace, not solely by notification returns. A pathname may remain cached after a targeted notification fails, even when an open object is retained and other notifications succeed.

## What happened

On 2026-08-08 [06c1a361](https://github.com/eunomia-bpf/ebpfos/commit/06c1a361) recorded entry/inode notification-order changes after an O_PATH-held object still yielded entry `-ENOENT`; its host gate passed but KVM remained decisive. [c764e37d](https://github.com/eunomia-bpf/ebpfos/commit/c764e37d) records preflight05: all three entry notifications returned `-ENOENT`, the withdrawn pathname stayed visible, and the backing-open counter did not rise, showing no fresh lookup. [The historical decision](https://github.com/eunomia-bpf/ebpfos/blob/c764e37d/docs/tmp/2026-08-07-spindle-rq2-fuse-epoch-fallback.md) used the pinned upstream connection-epoch notification after targeted `-ENOENT`, retaining inode invalidation and the visible-path/engagement oracles.

That commit reports fifteen host analyzer tests and explicitly leaves a fresh KVM preflight pending. This workstream did not rerun or claim it.

The later August 7 [preflight06 review](https://github.com/eunomia-bpf/ebpfos/blob/2483ad45/docs/tmp/2026-08-07-spindle-rq2-preflight06-result-review.md) records the previously pending fresh guest validation: all three entry ENOENT notifications used successful mainline epoch fallback, and non-root fstatat observed absence with unchanged backing-open counts. The [formal04 review](https://github.com/eunomia-bpf/ebpfos/blob/9838f35a/docs/tmp/2026-08-07-spindle-rq2-formal04-result-review.md) repeated those postconditions in ten FUSE boots. Raw: results/experiments/spindle-staging-rq2/20260808T084214Z-w6-rq2-formal04/. This closes the bounded withdrawal behavior; its loader-latency interval crosses parity, and unstable-thread resource numbers remained excluded.

## Root cause

The cached dentry remained usable after targeted invalidation did not find the expected entry. Notification status alone did not establish a new lookup or source-equivalent withdrawal.

## Options and trade-offs

Ignoring `-ENOENT` is low effort but preserves stale visibility. Reordering targeted notifications preserves narrow scope but had not established the required state. The configured upstream connection epoch invalidates a wider cache population with additional relookup cost and avoids project emulation. Visibility and engagement checks remain necessary. This is historical FUSE baseline semantics, not an eBPF component-runtime route; P4/P5 need actual effect/state preservation and stock admission separately.

## Decision and rule location

The historical baseline owned source-equivalent cache transitions; [design P4/P5](../../docs/design.md) owns observable behavior and effects, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest pending versus executed evidence.

## Notice it early

After notification, check withdrawal/republication and whether the next access reaches a fresh lookup; retain each status rather than accepting one combined success.

## Related lessons

[live object ownership](live-object-ownership.md), [workload oracle boundaries](workload-oracle-boundaries.md), [effect ledger retirement](effect-ledger-retirement.md).
