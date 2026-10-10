# Tracing and ops-table hooks were not a general replacement runtime

A hook that redirects one call does not automatically provide whole-component ownership, migration, coherent publication or a returning typed call between independently admitted programs.

## What happened

The [2026-06-to-09 phases](../history/2026-06-to-09-phases.md) records typed subsystem hooks and a synthetic CELL at `cc08ab0` on 2026-08-15. The pinned [execution-model study](../history/before-end-state/execution-model.md) distinguishes freplace (BPF target, no supported link update there), tail calls (one-way), dispatchers and subsystem-registered struct_ops. [LK native routes](../history/toolchain-before-end-state/lk-native-routes/README.md) and [structops evaluation](../history/runtime-before-end-state/structops-eval/README.md) retain the stopped route investigations. The [2026-10-06 removal](../history/2026-10-06-transitional-removal.md) retired native substitution.

## Root cause

The source study identifies mechanism-specific context and update rules. Inference: a shared word such as replacement hid the differences between attaching, calling, switching and owning live state.

## Options and trade-offs

Existing hooks are low-effort for a supported subsystem and keep native call semantics, but are not a universal typed linker and may add enter/exit overhead. Extending hooks per subsystem increases kernel policy and maintenance. Compiled component linking with generic quiescence and type versioning takes more runtime work but fits design P5/P6/P7. No source-level call-shape study alone establishes a cycle advantage.

## Decision and rule location

[Design Not part of the design](../design.md) removes individual native-function substitution routes; compiled calls and switching follow Architecture and Safety.

## Notice it early

Check the actual target kind, permitted context, returning-call behavior and update/lifetime API. Do not infer atomic component replacement from BTF presence or attachment success.

## Related lessons

[live object ownership](live-object-ownership.md), [native caller bridges](native-caller-bridges.md), [execution context](execution-context.md).
