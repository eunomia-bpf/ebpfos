# A callable prototype did not establish its execution context

A typed call can still be invalid in its actual task, interrupt, NMI or preemption context. Names such as irq and program-type eligibility do not supply that context proof.

## What happened

The pinned [execution-model study](../history/before-end-state/execution-model.md) shows the old sleepable executor could not be used in IRQ paths. The stopped [eventfd spin audit](../history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/STATUS.md) found waits/wake/task effects in source lock regions and refused unsafe outlining. The [U context archive](../history/2026-10-10-u-imports-rounds.md) records unresolved source scope summaries; [locking](../idioms/locking.md) states pairing does not prove deadlock freedom.

The [2026-10-05 loop-CFG control](../history/toolchain-before-end-state/p-loop-native-entries/CFG.md) made the context problem concrete in `down_read_trylock`: original source rejected for an infinite loop, while stepped source rejected because BPF_EXIT occurred inside its preemption-disabled region. Both emitted, neither admitted or executed; the compiler retained the scope instead of erasing it. Raw: `results/p-loop-cfg-20261005/{down-control,down-scope}/`. A faithful continuation must preserve caller-held context, CPU placement and eventual release across every step. A smaller loop body alone does not establish that protocol.

## Root cause

Inference: service naming and prototype compatibility hid caller-held state and scheduling dependencies. A source-function name matching a verifier-recognized operation does not automatically establish that operation’s abstract state.

## Options and trade-offs

Sleepable general routes are convenient but invalid for IRQ/NMI and add wrapper cost. Native fallback preserves a context temporarily but fails P1. Compiled context-typed entries and exact scope lowering require caller/callee analysis, CPU-stable re-entry and faithful barriers; they fit P3/P4/P7. Proving pairing is cheaper than proving liveness, so both scopes must remain explicit.

## Decision and rule location

[Design Execution and P7](../design.md) require typed contexts; [locking/RCU idioms](../idioms/locking.md) detail source obligations.

## Notice it early

Follow the real caller, scope open/close paths and possible sleeps. Verify IRQ/preemption/RCU state at every re-entry and call boundary.

## Related lessons

[percpu delta](percpu-delta.md), [llvm fence](llvm-fence.md), [global scope effects](global-scope-effects.md).
