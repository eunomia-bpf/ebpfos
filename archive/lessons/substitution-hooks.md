# Tracing and ops-table hooks were not a general replacement runtime

A hook that redirects one call does not automatically provide whole-component ownership, migration, coherent publication or a returning typed call between independently admitted programs.

## What happened

The [2026-06-to-09 phases](../history/2026-06-to-09-phases.md) records typed subsystem hooks and a synthetic CELL at `cc08ab0` on 2026-08-15. The pinned [execution-model study](../history/before-end-state/execution-model.md) distinguishes freplace (BPF target, no supported link update there), tail calls (one-way), dispatchers and subsystem-registered struct_ops. [LK native routes](../history/toolchain-before-end-state/lk-native-routes/README.md) and [structops evaluation](../history/runtime-before-end-state/structops-eval/README.md) retain the stopped route investigations. The [2026-10-06 removal](../history/2026-10-06-transitional-removal.md) retired native substitution.

The October 4 LK KVM probe gave exact evidence for the design correction in [5ad06bb3](https://github.com/eunomia-bpf/ebpfos/commit/5ad06bb3e2511ffec8b9a4c37fe7550a0b287c04). Extension-on-extension failed before instruction verification with “Cannot recursively attach” and errno 22; BPF_LINK_UPDATE on its freplace link also returned 22. Detaching restored the original fixture bodies, but that was not atomic publication or live epoch rollback. The old L1 admission also refused an extended program and required exclusive map leases; sealing first and attaching afterward would bypass that invariant. Raw `results/lk-component-linker-20261004/{pinned-compact,pinned-final-census}/`. [Whole LK initial and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md).

## Root cause

The source study identifies mechanism-specific context and update rules. Inference: a shared word such as replacement hid the differences between attaching, calling, switching and owning live state.

## Options and trade-offs

Existing hooks are low-effort for a supported subsystem and keep native call semantics, but are not a universal typed linker and may add enter/exit overhead. Extending hooks per subsystem increases kernel policy and maintenance. Compiled component linking with generic quiescence and type versioning takes more runtime work but fits design P5/P6/P7. No source-level call-shape study alone establishes a cycle advantage.

Dependency-order loading or placeholder functions cannot remove the observed extension-target ban. Detach/attach is available at small setup effort but exposes an interval without the replacement and supplies no multi-role migration rollback. A generic typed compiled runtime must retain actual call targets and use a coherent switching/lifetime protocol; the historical handle route supplied a different measured mechanism, now retired. The freplace call shape or a successful detach is no performance or whole-component safety result. [Whole LK initial and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md).

## Decision and rule location

[Design Not part of the design](../../docs/design.md) removes individual native-function substitution routes; compiled calls and switching follow Architecture and Safety.

## Notice it early

Check the actual target kind, permitted context, returning-call behavior and update/lifetime API. Do not infer atomic component replacement from BTF presence or attachment success.

Probe the exact target program type, extension nesting and link-update operation before planning a dependency cycle or claiming an atomic swap. Observe what happens between detach and reattach, and check that attachment changes cannot evade the admission/map-lifetime contract. [Whole LK initial and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md).

## Related lessons

[live object ownership](live-object-ownership.md), [native caller bridges](native-caller-bridges.md), [execution context](../../docs/dev/lessons/execution-context.md).
