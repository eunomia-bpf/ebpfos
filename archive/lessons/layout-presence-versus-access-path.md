# A containing record was mistaken for an accessed Linux idiom

A record containing a list or reference field does not establish that a function accesses that field. Classifying the entire nested layout can attach an idiom to unrelated operations and distort compiler priorities.

## What happened

On 2026-10-06, de8da77e introduced the C++ LLVM idiom census. Nested-type fixtures caught layout-wide overcounting; the repair classified list/reference accesses only from types along the actual GEP path. All 1,012 current definitions were measured, with 1,008 names joined to previous-image outcomes and four unmeasured. Eighteen host fixtures and unchanged normalized IR passed. Raw: `results/m2-idiom-census-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-idiom-census-for-design-before-rollout), [commit](https://github.com/eunomia-bpf/ebpfos/commit/de8da77e).

## Root cause

The detector used aggregate membership as a substitute for the instruction’s actual storage path. Inference: presence in a layout was confused with an executed source operation. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-idiom-census-for-design-before-rollout), [commit](https://github.com/eunomia-bpf/ebpfos/commit/de8da77e).

## Options and trade-offs

Walking all nested fields is inexpensive and broad but produces false positives and supplies no ownership fact. Following the actual GEP path costs type/value analysis and narrows coverage; erased paths remain unknown. It preserves Linux field identity and fits today’s exact source write sets. Stock admission still needs bounds, lifetime and real callee bodies; the correction establishes no runtime speed change. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-idiom-census-for-design-before-rollout), [commit](https://github.com/eunomia-bpf/ebpfos/commit/de8da77e).

## Decision and rule location

The census retained path-local classification. [Design function/type safety](../../docs/design.md) derives accessed layouts and written fields from actual IR; [source authority](source-census-authority.md) keeps observations distinct from ownership. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-idiom-census-for-design-before-rollout), [commit](https://github.com/eunomia-bpf/ebpfos/commit/de8da77e).

## Notice it early

Use two accesses into the same record: one to its list/reference member and one to an unrelated scalar. Check per-instruction paths rather than only type-level counts. [Zero-offset path loss](zero-offset-member-path.md) is a separate case of erasing a genuine member path. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-idiom-census-for-design-before-rollout), [commit](https://github.com/eunomia-bpf/ebpfos/commit/de8da77e).
