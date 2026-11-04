# A fixed wait slot did not identify every Linux wait queue

Lowering a wait primitive requires identifying the actual queue, its condition and the lock/wake protocol. A constant slot can support a narrow fixture while leaving multiple queues, different wait variants and atomic callers unresolved.

## What happened

On October 1, aa9462b2 lowered nonexclusive wait_event_interruptible_locked[_irq] through a typed marker into a handle-keyed L1 service. The whole W record explicitly says the arch marker uses wait slot zero; explicit prepare_to_wait loops, other variants and multiple independent queues per handle still needed semantic lowering. Its service snapshots a sequence while holding the handle lock, unlocks for the interruptible wait, then reacquires the lock; signal return is -ERESTARTSYS with the lock held, and writers must update and wake under that same lock. Host IR/ELF evidence is at results/w-blocking-20261001/combined/. The final record still had no runnable compiled eventfd provider. No observed multi-queue collision or compiled blocking execution is asserted. [Whole initial W record](https://github.com/eunomia-bpf/ebpfos/blob/aa9462b2/experiments/w-blocking/STATUS.md), [whole final W record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md).

## Root cause

The report directly identifies a partial queue mapping and assumed shared lock/wake discipline. Inference: translating the wait call's spelling did not recover the source object's full queue identity or condition-publication protocol. A handle for the enclosing object alone need not distinguish its independent queues. [Whole initial W record](https://github.com/eunomia-bpf/ebpfos/blob/aa9462b2/experiments/w-blocking/STATUS.md), [whole final W record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md).

## Options and trade-offs

A fixed slot and sequence service is inexpensive for a one-queue experiment but leaves source variants and object bindings unproved. Recovering queue fields, lock ownership, condition updates, waiter flags and callback closure costs compiler/runtime analysis while preserving Linux blocking behavior. Busy polling or merging queues could simplify implementation while changing CPU use, wakeups, ordering or signals. Native services preserved only a temporary prototype; today's runtime and synchronization policy must be compiled, with stock-accepted context and memory operations. No end-to-end performance comparison or complete verifier admission was measured here. [Whole initial W record](https://github.com/eunomia-bpf/ebpfos/blob/aa9462b2/experiments/w-blocking/STATUS.md), [whole final W record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md).

## Decision and rule location

W retained the queue/variant limits rather than claiming generic wait lowering. [Design Execution, Components and Verification](../../docs/design.md) and [locking idiom](../history/idioms/locking.md) own the current compiled protocol; the native wait service is retired. Complete queue identity and faithful compiled wait/wake/signal closure remain **open**. [Whole initial W record](https://github.com/eunomia-bpf/ebpfos/blob/aa9462b2/experiments/w-blocking/STATUS.md), [whole final W record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md).

## Notice it early

Before compiling a wait, enumerate distinct queues in the object and all producers that change the condition or wake it. Check registration, condition recheck, lock release/reacquisition and signal exit separately. Use two independently conditioned queues as a control; a successful one-queue or native-fallback run cannot establish that mapping. [Whole initial W record](https://github.com/eunomia-bpf/ebpfos/blob/aa9462b2/experiments/w-blocking/STATUS.md), [whole final W record](https://github.com/eunomia-bpf/ebpfos/blob/03319dab/experiments/w-blocking/STATUS.md).
