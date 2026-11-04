# A source update did not establish live layout migration

A real Linux type change can leave field byte offsets unchanged, fall outside the supported migration transformations, or require reconstruction of live synchronization state. Selecting that change as an upgrade demonstration does not establish automatic layout migration. The October 6 pipe demonstration was revised to expose these separate obligations. [First concrete candidate](https://github.com/eunomia-bpf/ebpfos/blob/5fe6b43044e9d593692cc4c1949b99aa462fa433/docs/related-work/new-capabilities.md), [revised candidates](https://github.com/eunomia-bpf/ebpfos/blob/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de/docs/related-work/new-capabilities.md).

## What happened

On 2026-10-06 at 23:52 UTC, 5fe6b430 proposed Linux change 3d252160b818 and its parent as a pipe update: a head/tail union and paired atomic observation addressed a reported wakeup hang. The review explicitly said this was not evidence of moved x86-64 byte offsets and that union conversion exceeded the generator's listed add/remove/reorder/rename/widen cases. At 23:57 UTC, bff13f3c preferred a source pair spanning 0ddad21d3e99, which split the pipe wait queue into reader and writer queues and changed splice/coredump accessors. It required checking both target BTF layouts, reconstructing wait queues and registrations, restarting sleeping calls, and accounting for the later splice wakeup fix 472e5b056f00. The union update remained a narrower control. Both records describe proposed experiments; neither reports KVM execution, stock admission or an implemented migration for these source pairs. [First review commit](https://github.com/eunomia-bpf/ebpfos/commit/5fe6b43044e9d593692cc4c1949b99aa462fa433), [candidate revision commit](https://github.com/eunomia-bpf/ebpfos/commit/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de), [whole revised plan](https://github.com/eunomia-bpf/ebpfos/blob/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de/docs/related-work/new-capabilities.md).

## Root cause

Inference: source evolution, changed storage layout, support in the migration generator and preservation of live behavior are distinct claims. A union can change typed access and atomicity without demonstrating moved storage. Splitting a queue supplies a stronger layout candidate but copying its lock/list bytes does not specify where sleeping tasks and registrations belong. The historical review states those limits; it supplies no observed corruption from an executed candidate. [Whole revised plan](https://github.com/eunomia-bpf/ebpfos/blob/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de/docs/related-work/new-capabilities.md).

## Options and trade-offs

A generated field reorder is a low-effort representation pilot, but demonstrates no unchanged-source Linux version update. The union source pair tests a real typed/atomicity change, with less evidence of relocation and extra generic union-lowering work. The queue split can test actual size/offset change once its BTFs confirm it, but needs the full accessor/callee closure, waiter reconstruction, wakeup semantics and rollback; choosing relevant fixes also avoids attributing a source bug to the compiler. Hand-writing a special migration would narrow the demonstration and conflict with automatic generic compilation. None of these choices supplies stock admission or measured replacement cost by itself. Today's [Design Compilation, Safety and What is proven](../../docs/design.md) requires unchanged input, compiled verified migration, preserved abstract state and coordinated type/accessor publication; its retained-field theorem covers only supported transformations. [Candidate comparison and limits](https://github.com/eunomia-bpf/ebpfos/blob/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de/docs/related-work/new-capabilities.md).

## Decision and rule location

The historical proposal selected the queue split as the stronger candidate and retained the union update as a narrower control, without claiming execution. [Design Safety and What is proven](../../docs/design.md) owns current migration obligations; [Design Measurement and testing](../../docs/design.md) requires a complete compiled closure and separate same-source native oracle. General live source-version migration remains open in [the implementation plan](../../docs/implementation.md), inferred from its current compilation milestone. [Historical selection](https://github.com/eunomia-bpf/ebpfos/commit/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de).

## Notice it early

Inspect both source diffs and actual target BTFs before naming a layout-change experiment. Identify which generic migration transformation applies and which live queues, locks, aliases and registrations require semantic reconstruction. Retain buffered data and sleeping users in the planned controls; distinguish a proposal, a generated plan, admission and execution. [Historical candidate requirements](https://github.com/eunomia-bpf/ebpfos/blob/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de/docs/related-work/new-capabilities.md).

## Related lessons

[Equal layouts with different meaning](state-layout-versus-meaning.md), [stale pointee layouts](stale-pointee-layouts.md), [wait rebinding and wakeup gaps](px1-wait-rebind-wakeup-gap.md).
