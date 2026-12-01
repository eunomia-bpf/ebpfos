# BTF type zero was classified as an unsupported return before checking effects

BTF type ID zero denotes a void result. Treating it as a missing type can stop call classification before revealing the function's real argument and effect obligations.

## What happened

On 2026-10-05, e56bbea8 made the C++ classifier continue ordinary argument checks for void returns while retaining effect-unknown void calls outside generated registration. The old 728 unsupported_return rows resolved into 590 mutable-pointer effects, 113 void effects needing semantics, twelve unsized pointers, two foreign pointers, one unsupported argument and ten still-unsupported aggregate returns. The 80-entry syscall include stayed byte-identical; no admission or composition gain was measured. Raw: results/u-void-authority-20261005/. [Whole U void-authority record](../history/2026-10-10-u-imports-rounds.md), [classifier commit](https://github.com/eunomia-bpf/ebpfos/commit/e56bbea8).

## Root cause

The complete U record identifies the zero sentinel being treated as unsupported rather than the valid void result. Inference: type-table lookup conflated absence of a result with failure to resolve a nonvoid type. [Whole U void-authority record](../history/2026-10-10-u-imports-rounds.md), [classifier commit](https://github.com/eunomia-bpf/ebpfos/commit/e56bbea8).

## Options and trade-offs

Recognizing the void sentinel improves honest classification at small compiler effort; it does not authorize lock, release, scheduling or IRQ effects. Registering a function from its void prototype alone ignores source effects and context. Keeping the generic unsupported label is conservative but obscures actionable causes. Native import registration is retired today; actual compiled callees must preserve those effects and pass stock checks. Reporting movement supplies no performance result. [Whole U void-authority record](../history/2026-10-10-u-imports-rounds.md), [classifier commit](https://github.com/eunomia-bpf/ebpfos/commit/e56bbea8).

## Decision and rule location

Void results reached argument/effect analysis and unsupported effects remained excluded. [Design Compilation and Calls through function pointers](../../docs/design.md), [execution context](../../docs/dev/lessons/execution-context.md) and [AGENTS.md](../../AGENTS.md) own actual source effects and stock admission. The classification defect was fixed; complete compiled effect closure remains **open**. [Whole U void-authority record](../history/2026-10-10-u-imports-rounds.md), [classifier commit](https://github.com/eunomia-bpf/ebpfos/commit/e56bbea8).

## Notice it early

Test zero result IDs separately from invalid nonzero IDs. Keep argument mutability, lifetime and context decisions visible after recognizing void, and compare emitted registrations rather than just label counts. [Whole U void-authority record](../history/2026-10-10-u-imports-rounds.md), [classifier commit](https://github.com/eunomia-bpf/ebpfos/commit/e56bbea8).

F7's source/BTF shared-state reader hit the same zero sentinel while describing
an inode's qualified `void *` members. libbpf's `btf__resolve_type` returns an
error when a modifier chain ends at void. Pointer-target layout descriptions
now walk modifiers before recognizing zero as void, retaining nonzero missing
types as errors. The failed derivation is in
`results/formal-f7/prepare-1.log`; no code was published by that preparation.
