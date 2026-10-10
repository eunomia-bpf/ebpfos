# Freelist storage overwrote a constructed slab payload

Allocator bookkeeping and the object constructor can write the same storage. Initializing a plausible object is insufficient if the free-list representation then destroys fields Linux expects at allocation.

## What happened

On 2026-09-08 [commit 47356c43](https://github.com/eunomia-bpf/ebpfos/commit/47356c43) added compiled cache sheaves for every successor CPU. On 09-09 [commit f6bba530](https://github.com/eunomia-bpf/ebpfos/commit/f6bba530) initialized source-compatible slab folios/cache metadata, [commit ead8d0fc](https://github.com/eunomia-bpf/ebpfos/commit/ead8d0fc) preserved constructed payload across freelist storage, and [commit 4f4560f5](https://github.com/eunomia-bpf/ebpfos/commit/4f4560f5) derived cold constructor state from LLVM. These commits document repairs to the retired bootstrap; no complete allocator equivalence or BusyBox success follows.

The [September 9 freelist record](https://github.com/eunomia-bpf/ebpfos/blob/ead8d0fc/results/slab-constructor-freelist-20260909/README.md) supplies the actual failing control: the old offset-zero freepointer destroyed radix-tree object 1’s constructor payload. Host execution of four unaltered source encode/decode/get/set helpers checked all 144 initialized constructor objects after the source calculate_sizes layout placed a freepointer after word-rounded inuse; `/tmp/slab-constructor-old-failure.txt` held the uncommitted old-image failure. The [cold-constructor follow-up](https://github.com/eunomia-bpf/ebpfos/blob/4f4560f5/results/cold-cache-constructors-20260909/README.md) derived all four actual constructors from LLVM and compared whole-object output for 800 objects against native original v32/v82 constructor execution, normalizing only certified self-pointer locations and checking guards. Frozen-byte validation covered 39 pools/11,628 slots; the canonical program was unchanged and still rejected its scalar cache pointer. These were host source/helper and frozen-state checks, with no KVM constructor or allocator execution, refill/free/concurrency proof or BusyBox result.

## Root cause

The generator wrote `kmem_cache.offset = 0`, so the real set_freepointer helper used the start of each object for its link even when constructor-established payload occupied that storage. The [actual repair](https://github.com/eunomia-bpf/ebpfos/commit/ead8d0fc9f5e59ac7826d4bdf5b9a7c347df55d9) separated object bytes, word-rounded inuse and aligned stride, placing constructor caches' freepointer after inuse and ordinary caches' freepointer in the middle word. All pool/sheaf/folio offsets then used the corrected stride. This was the supported cold, non-debug profile, not evidence for every SLUB configuration.

The [whole source-helper consumer](https://github.com/eunomia-bpf/ebpfos/blob/ead8d0fc9f5e59ac7826d4bdf5b9a7c347df55d9/results/slab-constructor-freelist-20260909/source_freelist.py) explicitly refused KASAN/freelist-hardening configurations, used narrow host declarations with the DWARF offset and compiled source encode/decode/get/set helpers. It compared payload before/after each write/read, but did not execute calculate_sizes, the allocation path or a concurrent free. The three missing constructors were a separate initialization omission, covered by [the source-constructor lesson](cold-state-pattern-missed-source-constructors.md).

## Options and trade-offs

Zero-fill is cheap but misses constructor semantics. Hand-written seed layouts track Linux poorly and create a second allocator implementation. Compiling the real constructor and allocator together preserves their ownership and ordering but costs closure and verifier work. Copying more native state may help diagnostics while retaining donor dependencies. Performance was not established by these initialization commits.

## Decision and rule location

[Design P1/P4/Bootstrap](../design.md) requires the real compiled initialization path; [AGENTS.md](../../AGENTS.md) forbids product-specific execution substitutes. Full allocator bootstrap remains open.

## Notice it early

Compare constructor-written bytes before and after free-list insertion, then allocate on every CPU. Track the exact freepointer offset and initialized cache metadata.
