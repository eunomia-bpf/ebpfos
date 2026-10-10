# Freelist storage overwrote a constructed slab payload

Allocator bookkeeping and the object constructor can write the same storage. Initializing a plausible object is insufficient if the free-list representation then destroys fields Linux expects at allocation.

## What happened

On 2026-09-08 [commit 47356c43](https://github.com/eunomia-bpf/ebpfos/commit/47356c43) added compiled cache sheaves for every successor CPU. On 09-09 [commit f6bba530](https://github.com/eunomia-bpf/ebpfos/commit/f6bba530) initialized source-compatible slab folios/cache metadata, [commit ead8d0fc](https://github.com/eunomia-bpf/ebpfos/commit/ead8d0fc) preserved constructed payload across freelist storage, and [commit 4f4560f5](https://github.com/eunomia-bpf/ebpfos/commit/4f4560f5) derived cold constructor state from LLVM. These commits document repairs to the retired bootstrap; no complete allocator equivalence or BusyBox success follows.

## Root cause

Inference from the repair subjects: cold state construction omitted allocator/constructor ordering and overlapping storage obligations.

## Options and trade-offs

Zero-fill is cheap but misses constructor semantics. Hand-written seed layouts track Linux poorly and create a second allocator implementation. Compiling the real constructor and allocator together preserves their ownership and ordering but costs closure and verifier work. Copying more native state may help diagnostics while retaining donor dependencies. Performance was not established by these initialization commits.

## Decision and rule location

[Design P1/P4/Bootstrap](../design.md) requires the real compiled initialization path; [AGENTS.md](../../AGENTS.md) forbids product-specific execution substitutes. Full allocator bootstrap remains open.

## Notice it early

Compare constructor-written bytes before and after free-list insertion, then allocate on every CPU. Track the exact freepointer offset and initialized cache metadata.
