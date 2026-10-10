# Unregistering callbacks did not retire every code reference

A component can leave code reachable through timers, work, notifiers, RCU callbacks or saved continuations after its entry binding changes. Removing a registration does not undo already completed effects.

## What happened

The [effect-ledger catalog](../idioms/effect-ledger-catalog.md) reviews actual Linux register/unregister pairs and nonrevertible writes. The 2026-10-07 [M2 closure history](../history/m2-closure-measurement-rounds.md) records stale callback and partial-wait model controls. The stopped [restricted device histories](../history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/) cover timer/work/IRQ drains with scoped native routes. [Switching obligations](../idioms/component-switching.md) retains queued/executing holders and rearm cycles.

The 2026-08-18 [lineage result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md), commit `51a6506f`, found that no longer executing E4 still left its binding, program, map and lease pinned by each foreground call. The gate drained and detached those holders, then tested role-only calls and reader repair. Raw `/home/will/workspace/ebpfos/results/split-lineage-retire-committed-20260818a`; it expressly excludes revocation of independently retained userspace FDs and general bounded drain liveness. Frozen execution counts alone had not established complete resource retirement.

## Root cause

Inference: a registration inventory or CPU-only quiescent sample omitted future producers and suspended references. Paired APIs describe intent, not completed retirement.

## Options and trade-offs

Only rebinding entries has low cost but can leave retired code live. Per-call version accounting tracks some work with hot-path overhead and is outside the chosen end state. Whole-call epochs, complete effect ownership and quiescence preserve direct calls at the cost of discovery, drain and independent handover work. Exact inverse/effect multiplicity keeps Linux behavior; stock verification alone does not prove that discovery.

## Decision and rule location

[Design Safety effect ledger and quiescence](../design.md) owns retirement; [switching obligations](../idioms/component-switching.md) states contexts and liveness requirements.

## Notice it early

Inventory queued work, active frames and every rearm path. Distinguish readiness notifications from conserved source operations.

## Related lessons

[switching rollback state](switching-rollback-state.md), [static call bindings](static-call-bindings.md), [execution context](execution-context.md).
