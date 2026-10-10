# A callable prototype did not establish its execution context

A typed call can still be invalid in its actual task, interrupt, NMI or preemption context. Names such as irq and program-type eligibility do not supply that context proof.

## What happened

The pinned [execution-model study](../history/before-end-state/execution-model.md) shows the old sleepable executor could not be used in IRQ paths. The stopped [eventfd spin audit](../history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/STATUS.md) found waits/wake/task effects in source lock regions and refused unsafe outlining. The [U context archive](../history/2026-10-10-u-imports-rounds.md) records unresolved source scope summaries; [locking](../idioms/locking.md) states pairing does not prove deadlock freedom.

The [2026-10-05 loop-CFG control](../history/toolchain-before-end-state/p-loop-native-entries/CFG.md) made the context problem concrete in `down_read_trylock`: original source rejected for an infinite loop, while stepped source rejected because BPF_EXIT occurred inside its preemption-disabled region. Both emitted, neither admitted or executed; the compiler retained the scope instead of erasing it. Raw: `results/p-loop-cfg-20261005/{down-control,down-scope}/`. A faithful continuation must preserve caller-held context, CPU placement and eventual release across every step. A smaller loop body alone does not establish that protocol.

The October 1 [whole W record in c096bab5](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md) gives the concrete mismatch: its L1 lock was a sleeping mutex, while eventfd's kernel-side signal path could be atomic. The record explicitly declined equivalence. A four-vCPU Linux 7.1.8 KUnit run passed four effect-service tests at `results/w-blocking-20261001/mutex-kunit-guest2/guest.log`; twelve source-derived F probes at `.../f-mutex-12-shim/` lost mutex as their first unresolved import, four reached verification and eight stopped at later imports. None ran as a live component. Static source-derived lock keys still had to agree across programs, and migration had to bind actual owned lock instances.

## Root cause

Inference: service naming and prototype compatibility hid caller-held state and scheduling dependencies. A source-function name matching a verifier-recognized operation does not automatically establish that operation’s abstract state.

Inference from [W's recorded boundary](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md): sharing lock/unlock signatures and testing a native mutex service does not retain source IRQ state, atomic entry eligibility or actual object lock identity. A source key and a live lock binding are different facts.

## Options and trade-offs

Sleepable general routes are convenient but invalid for IRQ/NMI and add wrapper cost. Native fallback preserves a context temporarily but fails P1. Compiled context-typed entries and exact scope lowering require caller/callee analysis, CPU-stable re-entry and faithful barriers; they fit P3/P4/P7. Proving pairing is cheaper than proving liveness, so both scopes must remain explicit.

A native handle mutex simplified the sleeping-path prototype and cleanup, but could not substitute for source IRQ spin behavior. Refusing unresolved atomic paths preserved the stated coverage limit. Compiling the original lock, IRQ and wait protocol costs context and object-identity analysis; erasing the critical section or permitting a sleep in atomic context changes Linux behavior. The [W controls](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md) measure service tests and import progress, with no live synchronization correctness, complete stock-admitted closure or runtime performance gain. Today's [Design Execution and Verification](../design.md) requires the actual compiled caller protocol.

## Decision and rule location

[Design Execution and P7](../design.md) require typed contexts; [locking/RCU idioms](../idioms/locking.md) detail source obligations.

## Notice it early

Follow the real caller, scope open/close paths and possible sleeps. Verify IRQ/preemption/RCU state at every re-entry and call boundary.

Enumerate every entry that shares the source lock, including kernel-side signal and callback paths. Check whether it can sleep and whether every program resolves the same live lock instance. Keep service KUnit success separate from source-provider execution. [Whole W boundary record](https://github.com/eunomia-bpf/ebpfos/blob/c096bab5/experiments/w-blocking/STATUS.md).

## Related lessons

[percpu delta](percpu-delta.md), [llvm fence](llvm-fence.md), [global scope effects](global-scope-effects.md).
