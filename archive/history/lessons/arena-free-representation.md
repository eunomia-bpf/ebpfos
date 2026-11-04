# An arena free call returned without freeing the intended page

A successful void allocator call does not show that the intended object was released. The value representation accepted by allocation, dereference and free must agree.

## What happened

The 2026-10-01 [arena lifecycle probe](../toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md) compares identical-image KVM runs: `results/arena-fault-free-offset-final2-20261001/` freed and reallocated the page, while `results/arena-fault-free-casted-final2-20261001/` retained data and could not allocate that address. `results/arena-fault-free-raw-return-final-20261001/` showed the uncast allocation return could be freed and reallocated. The source audit notes free masks to low 32 bits.

## Root cause

The report infers that the address-space cast altered the allocator’s expected representation. It does not establish that every converted pointer fails or a universal release delay.

## Options and trade-offs

Passing a converted pointer is easy but may retain the wrong allocation despite successful return. Preserving the raw allocator representation fixes the tested lifecycle, with compiler tracking effort and no added runtime copying. That diagnostic does not make an arena compatibility architecture fit P3/P4; the current product instead needs typed ownership protocols over original objects. Runtime success and stock argument admission are separate facts.

## Decision and rule location

[Design Not part of the design](../../../docs/design.md) retires arena compatibility; [allocation idiom](../idioms/allocation.md) requires actual lifetime and cleanup protocols.

## Notice it early

Observe post-free accessibility and reallocation, not just a return code. Track representation through every cast at allocation and release boundaries.

## Related lessons

[arena confinement](arena-confinement.md), [allocation reference protocols](../../lessons/allocation-reference-protocols.md), [fault semantics](../../lessons/fault-semantics.md).
