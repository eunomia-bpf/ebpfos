# Copying a futex word left its waiter on the old key

Equal futex word values at different addresses do not identify the same private wait queue. Moving the memory value without its address-keyed registration can strand a task that is already asleep.

## What happened

On 2026-10-10 [0d9d33fd](https://github.com/eunomia-bpf/ebpfos/commit/0d9d33fd) observed a native KVM task sleeping in `FUTEX_WAIT_PRIVATE` on a word containing 7. Copying to a distinct address, then publishing 8 and waking there, woke zero tasks in all eight copy-only controls. The original wait remained asleep after a deliberate 10 ms hold; a wake at the old address repaired it. Storage remained live. Evidence: [futex report](../../experiments/proto/archive/process-versions/futex-word-migration/README.md), [retained rounds](../history/2026-10-10-proto-futex-word-migration-rounds.md), `results/px1-futex-word-migration-20261010a/console.log.gz`. This was a native process diagnostic, with no code replacement, generated migration or eBPF admission.

## Root cause

Linux's `get_futex_key` derives a private key from address space and word address. Copying the value changes neither the queued key nor the sleeping call's original argument. The later requeue test exposes a separate [saved caller pointer](px1-futex-key-saved-pointer.md) obligation.

## Options and trade-offs

Keeping the word in place avoids both migration obligations and preserves the tested wait. Copying alone is easy but loses notification at the replacement address. Private compare/requeue can move the queue with additional syscall/coordination effort, but does not relocate saved callers or prove arbitrary futex protocols. Closing or freeing old storage would add lifetime hazards. The alternatives concern [Design P4/P5 wait restart and effect rebinding](../design.md); native syscall timings provide neither compiled-runtime admission nor a latency bound.

## Decision and rule location

[Design Safety](../design.md) owns registration preservation and wait restart. The control leaves general concurrent futex migration open; it adds no product algorithm or verifier policy.

## Notice it early

Keep a waiter asleep while relocating its predicate word. Observe its actual syscall key before and after migration, test wakes on both addresses, and retain the original storage until all callers are accounted for.

## Related lessons

[Saved futex caller pointers](px1-futex-key-saved-pointer.md), [epoll file identity](px1-epoll-file-identity.md), [migration interior pointers](px1-migration-interior-pointers.md), [effect retirement](effect-ledger-retirement.md).
