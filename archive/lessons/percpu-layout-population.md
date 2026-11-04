# Offline CPUs can retain state that must be migrated

## What happened

The [per-CPU population prototype](../../experiments/proto/archive/runtime/percpu-layout-population/README.md)
takes CPU 3 offline after an original call, migrates a record whose counter
and marker offsets swap, and publishes both new accessors before CPU 3
returns. All 16 online-only trials per separate native/stock-JIT KVM guest
leave CPU 3's counter short and increment its marker; the other CPUs match
the unchanged history. All 16 all-possible controls migrate the offline slot
through admitted code and preserve every CPU's state and helper returns.
Native/JIT match 384 combined CPU records and 2,688 stages; each guest runs
384 source calls, 768 helper calls, 112 migrations and 48 hotplug cycles.
All 65 stock loads admit and 64 links attach/close with zero unexpected
errors. [Analysis and raw path](../../experiments/proto/archive/runtime/percpu-layout-population/analysis.md)
and [summary](../../experiments/proto/archive/runtime/percpu-layout-population/summary.csv)
retain the measured bounds and native oracle's explicit array representation.

## Cause and choices

An online-CPU list identifies current execution locations, not every retained
per-CPU state instance. The stock per-CPU array keeps CPU 3's storage while
it is offline. New code later uses that storage with its new offsets.
Publishing every accessor does not supply the missing field transfer.

In this fixture, iterating all four possible slots with stock
`bpf_map_lookup_percpu_elem` reaches the offline instance from CPU 2.
This costs an extra transfer and preserves its retained logical values.
Reinitializing the returning CPU's state would instead discard its history.
A changing possible population would also require coordination with
allocation and retirement; this fixed four-slot control does not test it.

## Existing rule and early observation

[Design Components and Safety](../../docs/design.md) already requires migration of
every live object and coordinated publication of layout users. No new
product gate or verifier rule is added. Keep one populated CPU offline
through migration, observe the possible and online CPU lists, then check
its retained values and actual helper returns after it returns. An
online-only execution test misses this omitted instance.

[BTF layout versus live-object ownership](px1-btf-migration-quiescence.md)
describes the general registry obligation. [Accessor publication](shared-state-layout-versus-call-prototype.md)
describes omitted code users; this experiment publishes both users and
isolates omitted storage while an actual CPU is offline.
